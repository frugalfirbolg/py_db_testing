from __future__ import annotations

from typing import Any

from src import db


def _get_password_changes_for_user(user_id: int) -> list[dict[str, Any]]:
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, user_id, changed_at, initiated_by_forgot
                FROM password_changes
                WHERE user_id = %s
                ORDER BY id;
                """,
                (user_id,),
            )
            rows = cur.fetchall()
    return [dict(row) for row in rows]


def test_password_change_direct_creates_log_entry() -> None:
    user_id = db.insert_user(
        first_name="Alice",
        last_name="Example",
        email="alice@example.com",
        encrypted_password="old-hash",
    )

    db.change_password_direct(user_id=user_id, new_encrypted_password="new-hash")

    changes = _get_password_changes_for_user(user_id)
    assert len(changes) == 1
    change = changes[0]
    assert change["user_id"] == user_id
    assert change["changed_at"] is not None
    assert change["initiated_by_forgot"] is False


def test_password_change_via_forgot_creates_log_entry_flagged_true() -> None:
    user_id = db.insert_user(
        first_name="Bob",
        last_name="Example",
        email="bob@example.com",
        encrypted_password="old-hash",
    )

    db.change_password_via_forgot(user_id=user_id, new_encrypted_password="new-hash")

    changes = _get_password_changes_for_user(user_id)
    assert len(changes) == 1
    change = changes[0]
    assert change["user_id"] == user_id
    assert change["changed_at"] is not None
    assert change["initiated_by_forgot"] is True


def test_non_password_update_does_not_create_log_entry() -> None:
    user_id = db.insert_user(
        first_name="Carol",
        last_name="Example",
        email="carol@example.com",
        encrypted_password="same-hash",
    )

    # Change only a non-password field; trigger should not fire.
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET first_name = %s WHERE id = %s;",
                ("Caroline", user_id),
            )
        conn.commit()

    changes = _get_password_changes_for_user(user_id)
    assert changes == []

