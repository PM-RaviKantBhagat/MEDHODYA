"""Two users against every table, through the API's database login and through Supabase's own data API."""

import json
from collections.abc import Iterator

import httpx
import psycopg
import pytest
from conftest import API_DATABASE_URL, Account
from medhodya.services.account import EXPORT_TABLES
from seed import remove_library, seed_library, seed_user

# table: SQL that selects one user's rows, run as the database owner
OWNED = {
    "profiles": "id = %(u)s",
    "user_consents": "user_id = %(u)s",
    "birth_profiles": "owner_id = %(u)s",
    "chart_runs": "owner_id = %(u)s",
    **{
        t: "chart_run_id in (select id from chart_runs where owner_id = %(u)s)"
        for t in (
            "planetary_positions",
            "house_positions",
            "divisional_charts",
            "dasha_periods",
            "rule_evaluations",
            "career_reports",
        )
    },  # fmt: skip
    "compatibility_reports": "owner_id = %(u)s",
    "compatibility_scores": "report_id in (select id from compatibility_reports where owner_id = %(u)s)",
    "ai_conversations": "user_id = %(u)s",
    "ai_messages": "conversation_id in (select id from ai_conversations where user_id = %(u)s)",
    "ai_citations": "message_id in (select m.id from ai_messages m join ai_conversations c"
    " on c.id = m.conversation_id where c.user_id = %(u)s)",
}
SHARED = {"source_texts", "source_passages", "jyotish_rules", "rule_sources"}
SERVER_ONLY = {"passage_embeddings", "ingestion_jobs", "source_intake_events"}
WRITABLE = {"user_consents": "a", "profiles": "w", "birth_profiles": "awd", "ai_conversations": "awd"}


@pytest.fixture
def world(two, admin_db) -> Iterator[tuple[Account, Account, dict, dict, dict]]:
    a, b = two
    library = seed_library(admin_db)
    rows = seed_user(admin_db, a.id, library), seed_user(admin_db, b.id, library)
    yield a, b, *rows, library
    admin_db.execute("delete from auth.users where id = any(%s::uuid[])", ([a.id, b.id],))
    remove_library(admin_db, library)


@pytest.fixture
def as_a(world) -> Iterator[psycopg.Connection]:
    """Exactly what the API does: log in as medhodya_api, set the identity, switch role."""
    with psycopg.connect(API_DATABASE_URL, autocommit=True) as conn:
        conn.execute(
            "select set_config('request.jwt.claims', %s, false)",
            (json.dumps({"sub": world[0].id, "role": "authenticated"}),),
        )
        conn.execute("set role authenticated")
        yield conn


def public_tables(db) -> set[str]:
    return {r["tablename"] for r in db.execute("select tablename from pg_tables where schemaname = 'public'")}


def test_every_table_is_classified_here(admin_db):
    assert public_tables(admin_db) == set(OWNED) | SHARED | SERVER_ONLY
    assert set(EXPORT_TABLES) == set(OWNED), "data export must cover every table that holds user data"


def test_row_level_security_is_on_everywhere(admin_db):
    off = admin_db.execute(
        "select relname from pg_class where relnamespace = 'public'::regnamespace and relkind = 'r'"
        " and not relrowsecurity"
    ).fetchall()
    assert off == []


def test_signed_out_role_has_no_table_rights(admin_db):
    grants = admin_db.execute(
        "select relname from pg_class where relnamespace in ('public'::regnamespace, 'private'::regnamespace)"
        " and relkind = 'r' and has_any_column_privilege('anon', oid, 'select, insert, update, references')"
    ).fetchall()
    assert grants == []


def test_signed_in_role_can_write_only_the_listed_tables(admin_db):
    for table in public_tables(admin_db):
        row = admin_db.execute(
            "select has_any_column_privilege('authenticated', %(t)s, 'insert') a,"
            " has_any_column_privilege('authenticated', %(t)s, 'update') w,"
            " has_table_privilege('authenticated', %(t)s, 'delete') d,"
            " has_table_privilege('authenticated', %(t)s, 'truncate') t",
            {"t": f"public.{table}"},
        ).fetchone()
        assert "".join(k for k in "awdt" if row[k]) == WRITABLE.get(table, ""), table


@pytest.mark.parametrize("table", OWNED)
def test_a_reads_only_own_rows(table, world, as_a, admin_db):
    a, b, *_ = world
    mine = admin_db.execute(
        f"select to_jsonb(t) r from {table} t where {OWNED[table]}", {"u": a.id}
    ).fetchall()
    theirs = admin_db.execute(f"select 1 from {table} t where {OWNED[table]}", {"u": b.id}).fetchall()
    assert mine and theirs, "the test needs rows for both users"
    seen = [r[0] for r in as_a.execute(f"select to_jsonb(t) from {table} t").fetchall()]
    assert sorted(map(str, seen)) == sorted(str(r["r"]) for r in mine)


@pytest.mark.parametrize("table", OWNED)
def test_same_through_supabase_data_api(table, world, stack, admin_db):
    """Even if someone skips our API and calls Supabase directly with a valid token."""
    a = world[0]
    url = f"{stack['API_URL']}/rest/v1/{table}?select=*"
    key = {"apikey": stack["PUBLISHABLE_KEY"]}
    own = admin_db.execute(f"select count(*) n from {table} where {OWNED[table]}", {"u": a.id}).fetchone()[
        "n"
    ]
    signed_in = httpx.get(url, headers={**key, **a.headers})
    assert signed_in.status_code == 200 and len(signed_in.json()) == own
    signed_out = httpx.get(url, headers=key)
    assert signed_out.status_code in (401, 403), signed_out.text


@pytest.mark.parametrize("table", SHARED)
def test_shared_tables_show_only_cleared_and_approved(table, world, as_a):
    library = world[4]
    seen = str(as_a.execute(f"select to_jsonb(t) from {table} t").fetchall())
    assert library["open"] in seen or library["passage"] in seen or library["rule"] in seen
    for hidden in ("closed", "hidden", "draft"):
        assert library[hidden] not in seen


def denied(conn, query, params=None):
    with pytest.raises(psycopg.Error) as caught:
        conn.execute(query, params)
    return caught.value


@pytest.mark.parametrize("table", [*SERVER_ONLY, "private.audit_events", "private.staff_roles", "auth.users"])
def test_server_only_tables_are_closed(table, as_a):
    assert isinstance(denied(as_a, f"select * from {table}"), psycopg.errors.InsufficientPrivilege)


def test_a_cannot_change_bs_rows(world, as_a):
    b, rb = world[1], world[3]
    for query in (
        "update birth_profiles set display_name = 'x' where id = %(birth)s",
        "delete from birth_profiles where id = %(birth)s",
        "update ai_conversations set title = 'x' where id = %(chat)s",
        "delete from ai_conversations where id = %(chat)s",
        "update profiles set display_name = 'x' where id = %(owner)s",
    ):
        assert as_a.execute(query, rb).rowcount == 0, query
    denied(as_a, "insert into birth_profiles (owner_id, birth_date, time_accuracy, birthplace, latitude,"
                 " longitude, timezone) values (%s, '1990-01-01', 'unknown', 'x', 1, 1, 'UTC')", (b.id,))  # fmt: skip
    denied(as_a, "insert into user_consents (user_id, purpose, granted, notice_version, notice_language)"
                 " values (%s, 'terms', true, 'x', 'en')", (b.id,))  # fmt: skip


def test_a_cannot_attach_bs_records(world, as_a, admin_db):
    a, _, ra, rb, _ = world
    denied(as_a, "insert into ai_conversations (user_id, mode, selected_profile_id, language)"
                 " values (%s, 'personal', %s, 'hi')", (a.id, rb["birth"]))  # fmt: skip
    denied(as_a, "update birth_profiles set owner_id = %s where id = %s", (rb["owner"], ra["birth"]))
    # Not even the server role can match charts across two owners.
    denied(admin_db, "insert into compatibility_reports (owner_id, profile_a_chart_run_id, profile_b_chart_run_id,"
                     " role_convention, ruleset_version) values (%s, %s, %s, '{}', 'x')",
           (a.id, ra["run"], rb["run"]))  # fmt: skip


def test_results_and_records_cannot_be_forged(world, as_a, admin_db):
    a, _, ra, *_ = world
    denied(as_a, "insert into ai_messages (conversation_id, role, content, model)"
                 " values (%(chat)s, 'assistant', 'x', 'x')", ra)  # fmt: skip
    denied(as_a, "insert into career_reports (chart_run_id, ruleset_version, report_data)"
                 " values (%(run2)s, 'x', '{}')", ra)  # fmt: skip
    denied(as_a, "insert into user_consents (user_id, purpose, granted, notice_version, notice_language, created_at)"
                 " values (%s, 'terms', true, 'x', 'en', '2020-01-01')", (a.id,))  # fmt: skip
    denied(as_a, "delete from user_consents")
    denied(as_a, "update profiles set created_at = now()")
    denied(as_a, "select private.delete_my_account()")
    for table in ("chart_runs", "planetary_positions", "compatibility_scores", "user_consents"):
        column = {"chart_runs": "ayanamsa", "planetary_positions": "planet", "compatibility_scores": "koota"}
        name = column.get(table, "purpose")
        assert "immutable" in str(denied(admin_db, f"update {table} set {name} = {name}")), table


def test_data_rules(world, admin_db):
    owner = {"o": world[0].id, **world[4]}
    denied(admin_db, "insert into birth_profiles (owner_id, birth_date, local_birth_time, time_accuracy, birthplace,"
                     " latitude, longitude, timezone) values (%(o)s, '1990-01-01', '10:00', 'unknown', 'x', 1, 1,"
                     " 'UTC')", owner)  # fmt: skip
    denied(admin_db, "update source_texts set may_retrieve = true where id = %(closed)s", owner)
    denied(admin_db, "update jyotish_rules set conditions = '{\"a\": 1}' where id = %(rule)s", owner)
    denied(admin_db, "update jyotish_rules set review_status = 'approved' where id = %(draft)s", owner)


def test_api_login_holds_no_table_rights_itself(stack):
    with psycopg.connect(API_DATABASE_URL, autocommit=True) as conn:
        for table in ("profiles", "birth_profiles", "private.audit_events", "auth.users"):
            assert isinstance(denied(conn, f"select * from {table}"), psycopg.errors.InsufficientPrivilege)
        denied(conn, "set role service_role")
        denied(conn, "set role postgres")
        assert "no signed-in user" in str(denied(conn, "select private.delete_my_account()"))
