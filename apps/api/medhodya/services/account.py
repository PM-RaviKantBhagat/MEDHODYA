from datetime import UTC, datetime
from typing import Any

from psycopg import sql

from medhodya.auth import User
from medhodya.db import Connection, as_server, as_user
from medhodya.errors import ApiError, ErrorCode

# Change this whenever the terms or privacy notice changes meaning. Users are then asked again.
NOTICE_VERSION = "2026-12-draft-3"
REQUIRED_CONSENTS = ("terms", "adult_declaration")

# Every table that can hold a user's own rows. A test fails if a new one is missing here.
EXPORT_TABLES = (
    "profiles",
    "user_consents",
    "birth_profiles",
    "chart_runs",
    "planetary_positions",
    "house_positions",
    "divisional_charts",
    "dasha_periods",
    "rule_evaluations",
    "compatibility_reports",
    "compatibility_scores",
    "career_reports",
    "ai_conversations",
    "ai_messages",
    "ai_citations",
)


def _profile(conn: Connection) -> dict[str, Any]:
    row = conn.execute("select id, display_name, preferred_language, created_at from profiles").fetchone()
    if row is None:  # a token can outlive its account by up to an hour
        raise ApiError(401, ErrorCode.account_not_found)
    return row


def _latest_consents(conn: Connection) -> dict[str, dict[str, Any]]:
    rows = conn.execute(
        "select distinct on (purpose) purpose, granted, notice_version"
        " from user_consents order by purpose, created_at desc"
    ).fetchall()
    return {r["purpose"]: r for r in rows}


def _missing(latest: dict[str, dict[str, Any]]) -> list[str]:
    def valid(purpose: str) -> bool:
        row = latest.get(purpose)
        return row is not None and row["granted"] and row["notice_version"] == NOTICE_VERSION

    return [p for p in REQUIRED_CONSENTS if not valid(p)]


def _me(conn: Connection, user: User) -> dict[str, Any]:
    return {**_profile(conn), "email": user.email, "consents_needed": _missing(_latest_consents(conn))}


def get_me(user: User) -> dict[str, Any]:
    with as_user(user) as conn:
        return _me(conn, user)


def update_me(user: User, changes: dict[str, Any]) -> dict[str, Any]:
    with as_user(user) as conn:
        if changes:
            assignments = sql.SQL(", ").join(
                sql.SQL("{} = {}").format(sql.Identifier(k), sql.Placeholder(k)) for k in changes
            )
            query = sql.SQL("update profiles set {} where id = {}").format(
                assignments, sql.Placeholder("_id")
            )
            conn.execute(query, {**changes, "_id": user.id})
        return _me(conn, user)


def list_consents(user: User) -> dict[str, Any]:
    with as_user(user) as conn:
        _profile(conn)
        history = conn.execute(
            "select purpose, granted, notice_version, notice_language, created_at"
            " from user_consents order by created_at desc, purpose"
        ).fetchall()
        return {
            "notice_version": NOTICE_VERSION,
            "needed": _missing(_latest_consents(conn)),
            "history": history,
        }


def add_consents(
    user: User, purposes: list[str], granted: bool, notice_version: str, language: str
) -> dict[str, Any]:
    if notice_version != NOTICE_VERSION:
        raise ApiError(409, ErrorCode.notice_outdated, {"notice_version": NOTICE_VERSION})
    with as_user(user) as conn:
        _profile(conn)
        with conn.cursor() as cur:
            cur.executemany(
                "insert into user_consents (user_id, purpose, granted, notice_version, notice_language)"
                " values (%s, %s, %s, %s, %s)",
                [(user.id, p, granted, notice_version, language) for p in purposes],
            )
    return list_consents(user)


def export(user: User) -> dict[str, Any]:
    with as_user(user) as conn:
        _profile(conn)
        data = {
            table: [
                r["row"]
                for r in conn.execute(
                    sql.SQL("select to_jsonb(t) as row from {} t").format(sql.Identifier(table))
                ).fetchall()
            ]
            for table in EXPORT_TABLES
        }
    with as_server(user) as conn:
        conn.execute("select private.record_audit('data_exported')")
    return {
        "format": "medhodya-export-1",
        "exported_at": datetime.now(UTC),
        "account": {"id": user.id, "email": user.email},
        "data": data,
    }


def delete(user: User) -> None:
    with as_server(user) as conn:
        row = conn.execute("select private.delete_my_account() as deleted").fetchone()
        if row is None or not row["deleted"]:
            raise ApiError(401, ErrorCode.account_not_found)
