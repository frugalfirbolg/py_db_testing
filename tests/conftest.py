from __future__ import annotations

import time
from typing import Iterator

import psycopg2
import pytest

from src.db import get_connection, initialize_database


def _wait_for_db(max_attempts: int = 10, delay_seconds: float = 1.0) -> None:
    """
    Wait for the Postgres database to become available.
    """
    last_error: Exception | None = None
    for _ in range(max_attempts):
        try:
            conn = get_connection()
            conn.close()
            return
        except Exception as exc:  # pragma: no cover - best-effort startup helper
            last_error = exc
            time.sleep(delay_seconds)
    if last_error is not None:
        raise last_error


@pytest.fixture(scope="session", autouse=True)
def setup_database() -> Iterator[None]:
    """
    Ensure the database schema and triggers are applied once per test session.
    """
    _wait_for_db()
    initialize_database()
    yield


@pytest.fixture(autouse=True)
def clean_tables() -> Iterator[None]:
    """
    Clean out data between tests so each test has a fresh database state.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "TRUNCATE purchases, password_changes, users RESTART IDENTITY CASCADE;"
            )
        conn.commit()
    yield

