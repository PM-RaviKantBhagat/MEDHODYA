"""Database access. The API logs in as medhodya_api, which has no table rights of its own."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from typing import Any

import psycopg
from psycopg.rows import DictRow, dict_row
from psycopg_pool import ConnectionPool

from medhodya.auth import User
from medhodya.config import get_settings

Connection = psycopg.Connection[DictRow]


@lru_cache
def pool() -> ConnectionPool[Connection]:
    return ConnectionPool(
        get_settings().database_url,
        connection_class=psycopg.Connection[DictRow],
        # prepare_threshold=None keeps this working behind Supabase's transaction pooler.
        kwargs={"row_factory": dict_row, "prepare_threshold": None, "connect_timeout": 5},
        min_size=1,
        max_size=10,
        timeout=5,
        open=False,
    )


def _set_identity(conn: Connection, user: User) -> None:
    claims: dict[str, Any] = {"sub": user.id, "role": "authenticated"}
    conn.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps(claims),))


@contextmanager
def as_user(user: User) -> Iterator[Connection]:
    """A transaction in which row-level security limits every query to this user's rows."""
    with pool().connection() as conn, conn.transaction():
        _set_identity(conn, user)
        conn.execute("set local role authenticated")
        yield conn


@contextmanager
def as_server(user: User) -> Iterator[Connection]:
    """A transaction for the few server-only functions. They act on this user and no other."""
    with pool().connection() as conn, conn.transaction():
        _set_identity(conn, user)
        yield conn
