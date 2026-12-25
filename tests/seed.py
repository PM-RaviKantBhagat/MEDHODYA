"""One row in every table that can hold a user's data. Values are synthetic, not real charts."""

import uuid

import psycopg


def seed_library(db: psycopg.Connection) -> dict[str, str]:
    """A cleared book with an approved passage and rule, and a restricted book nobody may read."""
    ids = {k: str(uuid.uuid4()) for k in ("open", "closed", "passage", "hidden", "rule", "draft")}
    db.execute(
        "insert into source_texts (id, title, language, category, rights_status, may_retrieve, may_display_quote)"
        " values (%(open)s, 'synthetic', 'en', 'test', 'public_domain', true, true),"
        "        (%(closed)s, 'synthetic', 'en', 'test', 'restricted', false, false)",
        ids,
    )
    db.execute(
        "insert into source_passages (id, source_id, original_text, language, extraction_method,"
        " verification_status) values (%(passage)s, %(open)s, 'synthetic', 'en', 'typed', 'approved'),"
        " (%(hidden)s, %(closed)s, 'synthetic', 'en', 'typed', 'approved')",
        ids,
    )
    db.execute(
        "insert into passage_embeddings (passage_id, model, embedding)"
        " values (%(passage)s, 'test', array_fill(0.1, array[1024])::extensions.vector)",
        ids,
    )
    db.execute(
        "insert into jyotish_rules (id, rule_code, version, ruleset, tradition, category, conditions,"
        " interpretation, confidence, proposed_by, review_status, reviewed_at) values"
        " (%(rule)s, %(rule)s, 1, 'test', 'test', 'test', '{}', '{}', 'direct_verse', 'human', 'approved', now()),"
        " (%(draft)s, %(draft)s, 1, 'test', 'test', 'test', '{}', '{}', 'direct_verse', 'ai_extraction',"
        "  'candidate', null)",
        ids,
    )
    db.execute(
        "insert into rule_sources (rule_id, passage_id, citation_type) values"
        " (%(rule)s, %(passage)s, 'states'), (%(draft)s, %(passage)s, 'states')",
        ids,
    )
    db.execute("insert into ingestion_jobs (source_id, stage) values (%(open)s, 'test')", ids)
    return ids


def remove_library(db: psycopg.Connection, ids: dict[str, str]) -> None:
    db.execute("delete from rule_evaluations where rule_id = %(rule)s", ids)
    db.execute("delete from ai_citations where passage_id = %(passage)s", ids)
    db.execute("delete from jyotish_rules where id in (%(rule)s, %(draft)s)", ids)
    db.execute("delete from source_passages where id in (%(passage)s, %(hidden)s)", ids)
    db.execute("delete from source_texts where id in (%(open)s, %(closed)s)", ids)


def seed_user(db: psycopg.Connection, owner: str, library: dict[str, str]) -> dict[str, str]:
    ids = {k: str(uuid.uuid4()) for k in ("birth", "run", "run2", "report", "chat", "message")}
    ids |= {"owner": owner, "rule": library["rule"], "passage": library["passage"]}
    q = db.execute
    q("insert into user_consents (user_id, purpose, granted, notice_version, notice_language)"
      " values (%(owner)s, 'terms', true, 'test', 'hi')", ids)  # fmt: skip
    q("insert into birth_profiles (id, owner_id, birth_date, local_birth_time, time_accuracy, birthplace,"
      " latitude, longitude, timezone) values (%(birth)s, %(owner)s, '1990-01-01', '10:00', 'exact', 'Pune',"
      " 18.5, 73.8, 'Asia/Kolkata')", ids)  # fmt: skip
    for key in ("run", "run2"):
        q("insert into chart_runs (id, owner_id, birth_profile_id, input_snapshot, input_hash, engine_version,"
          " ephemeris_version, timezone_database_version, convention_version, ayanamsa, ayanamsa_degrees,"
          " house_system, node_type, has_birth_time) values (%(id)s, %(owner)s, %(birth)s, '{}', %(id)s, 't',"
          " 't', 't', 't', 'lahiri', 23.7, 'whole_sign', 'mean', true)", {**ids, "id": ids[key]})  # fmt: skip
    q("insert into planetary_positions (chart_run_id, planet, longitude, sign, degree, nakshatra, pada, speed,"
      " retrograde) values (%(run)s, 'sun', 256, 9, 16, 20, 1, 1, false)", ids)  # fmt: skip
    q(
        "insert into house_positions (chart_run_id, house_number, sign, cusp_longitude) values (%(run)s,1,1,0)",
        ids,
    )
    q(
        "insert into divisional_charts (chart_run_id, division, method, chart_data) values (%(run)s,9,'t','{}')",
        ids,
    )
    q("insert into dasha_periods (chart_run_id, level, planet, start_at, end_at)"
      " values (%(run)s, 1, 'sun', '2000-01-01', '2006-01-01')", ids)  # fmt: skip
    q("insert into rule_evaluations (chart_run_id, rule_id, evaluation_result, evidence, evaluation_version)"
      " values (%(run)s, %(rule)s, 'present', '{}', 't')", ids)  # fmt: skip
    q(
        "insert into career_reports (chart_run_id, ruleset_version, report_data) values (%(run)s, 't', '{}')",
        ids,
    )
    q("insert into compatibility_reports (id, owner_id, profile_a_chart_run_id, profile_b_chart_run_id,"
      " role_convention, ruleset_version) values (%(report)s, %(owner)s, %(run)s, %(run2)s, '{}', 't')", ids)  # fmt: skip
    q("insert into compatibility_scores (report_id, koota, obtained_score, maximum_score, explanation_key,"
      " evaluation_details) values (%(report)s, 'nadi', 8, 8, 't', '{}')", ids)  # fmt: skip
    q("insert into ai_conversations (id, user_id, mode, selected_profile_id, language)"
      " values (%(chat)s, %(owner)s, 'personal', %(birth)s, 'hi')", ids)  # fmt: skip
    q("insert into ai_messages (id, conversation_id, role, content, model)"
      " values (%(message)s, %(chat)s, 'assistant', 'synthetic', 'test')", ids)  # fmt: skip
    q("insert into ai_citations (message_id, passage_id) values (%(message)s, %(passage)s)", ids)
    return ids
