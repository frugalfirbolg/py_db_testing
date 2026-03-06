from __future__ import annotations

import pathlib
from typing import Any

import psycopg2
from psycopg2.extras import DictCursor

from .config import get_db_config


BASE_DIR = pathlib.Path(__file__).resolve().parents[1]


def get_connection():
    """
    Create a new connection to the Postgres database using the current config.
    """
    cfg = get_db_config()
    return psycopg2.connect(
        host=cfg.host,
        port=cfg.port,
        dbname=cfg.dbname,
        user=cfg.user,
        password=cfg.password,
        cursor_factory=DictCursor,
    )


def _run_sql_file(path: pathlib.Path) -> None:
    sql = path.read_text()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()


def initialize_database() -> None:
    """
    Apply the core schema and trigger definitions to the database.
    """
    _run_sql_file(BASE_DIR / "db" / "schema.sql")
    _run_sql_file(BASE_DIR / "db" / "triggers.sql")


def insert_user(
    first_name: str,
    last_name: str,
    email: str,
    encrypted_password: str,
) -> int:
    """
    Insert a new user row and return the generated user ID.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (first_name, last_name, email, encrypted_password)
                VALUES (%s, %s, %s, %s)
                RETURNING id;
                """,
                (first_name, last_name, email, encrypted_password),
            )
            row: Any = cur.fetchone()
        conn.commit()
    return int(row["id"])


def _set_password_change_context(
    cur, *, initiated_by_forgot: bool
) -> None:
    """
    Set a Postgres custom configuration variable in the current session/transaction
    so that the trigger can determine how the password change was initiated.
    """
    value = "true" if initiated_by_forgot else "false"
    # Use set_config with is_local = true so the setting is local to this transaction.
    cur.execute(
        "SELECT set_config('app.password_change_initiated_by_forgot', %s, true);",
        (value,),
    )


def _change_password(
    user_id: int,
    new_encrypted_password: str,
    *,
    initiated_by_forgot: bool,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            _set_password_change_context(cur, initiated_by_forgot=initiated_by_forgot)
            cur.execute(
                "UPDATE users SET encrypted_password = %s WHERE id = %s;",
                (new_encrypted_password, user_id),
            )
        conn.commit()


def change_password_direct(user_id: int, new_encrypted_password: str) -> None:
    """
    Change a user's password via a direct (non-forgot-password) flow.
    """
    _change_password(
        user_id=user_id,
        new_encrypted_password=new_encrypted_password,
        initiated_by_forgot=False,
    )


def change_password_via_forgot(user_id: int, new_encrypted_password: str) -> None:
    """
    Change a user's password via a Forgot Password flow.
    """
    _change_password(
        user_id=user_id,
        new_encrypted_password=new_encrypted_password,
        initiated_by_forgot=True,
    )

