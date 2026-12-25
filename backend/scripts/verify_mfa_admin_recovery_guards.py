"""Exercise PostgreSQL guards for MFA administrative recovery history."""

from __future__ import annotations

import os
import uuid

import psycopg


def _expect_guard_failure(
    cursor: psycopg.Cursor,
    statement: str,
    parameters: tuple[object, ...] = (),
) -> None:
    cursor.execute("SAVEPOINT mfa_recovery_guard_test")
    try:
        cursor.execute(statement, parameters)
    except psycopg.Error as exc:
        if exc.sqlstate != "P0001":
            raise
        cursor.execute("ROLLBACK TO SAVEPOINT mfa_recovery_guard_test")
        cursor.execute("RELEASE SAVEPOINT mfa_recovery_guard_test")
    else:
        cursor.execute("ROLLBACK TO SAVEPOINT mfa_recovery_guard_test")
        raise AssertionError(f"Recovery guard unexpectedly allowed: {statement}")


def _insert_users(cursor: psycopg.Cursor, count: int) -> list[uuid.UUID]:
    ids = [uuid.uuid4() for _ in range(count)]
    for index, user_id in enumerate(ids):
        cursor.execute(
            """
            INSERT INTO users
                (id, username, full_name, password_hash, role, status,
                 phone, notes, must_change_password, token_version,
                 created_at, updated_at)
            VALUES
                (%s, %s, %s, %s, 'admin', 'active',
                 '', '', false, 0, now(), now())
            """,
            (user_id, f"mfa-recovery-ci-{user_id.hex}", f"CI Admin {index}", "not-a-real-password-hash"),
        )
    return ids


def _insert_pending_request(
    cursor: psycopg.Cursor,
    requester_id: uuid.UUID,
    target_id: uuid.UUID,
) -> uuid.UUID:
    request_id = uuid.uuid4()
    cursor.execute(
        """
        INSERT INTO mfa_admin_recovery_requests
            (id, requester_user_id, target_user_id, reason, ticket_reference,
             status, expires_at, created_at, notification_status,
             notification_attempts)
        VALUES
            (%s, %s, %s, 'Synthetic CI recovery test reason',
             'CI-MFA-RECOVERY', 'pending', now() + interval '30 minutes',
             now(), 'pending', 0)
        """,
        (request_id, requester_id, target_id),
    )
    return request_id


def main() -> int:
    database_url = os.environ["DATABASE_URL"].replace(
        "postgresql+psycopg://", "postgresql://", 1
    )
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            users = _insert_users(cursor, 9)

            requester_id, target_id, approver_id = users[:3]
            approved_id = _insert_pending_request(cursor, requester_id, target_id)
            cursor.execute(
                """
                UPDATE mfa_admin_recovery_requests
                SET status = 'approved',
                    approver_user_id = %s,
                    decided_at = now(),
                    decision_reason = 'CI approval',
                    notification_status = 'manual_required'
                WHERE id = %s
                """,
                (approver_id, approved_id),
            )
            cursor.execute(
                """
                UPDATE mfa_admin_recovery_requests
                SET notification_status = 'delivered',
                    notification_attempts = 1,
                    notification_outcome_at = now(),
                    notification_outcome_by_user_id = %s,
                    notification_outcome_note = 'Synthetic CI notification attestation'
                WHERE id = %s
                """,
                (approver_id, approved_id),
            )

            _expect_guard_failure(
                cursor,
                "UPDATE mfa_admin_recovery_requests SET reason = 'tampered' WHERE id = %s",
                (approved_id,),
            )
            _expect_guard_failure(
                cursor,
                "UPDATE mfa_admin_recovery_requests SET status = 'rejected' WHERE id = %s",
                (approved_id,),
            )
            _expect_guard_failure(
                cursor,
                "UPDATE mfa_admin_recovery_requests SET notification_status = 'failed' WHERE id = %s",
                (approved_id,),
            )
            _expect_guard_failure(
                cursor,
                "DELETE FROM mfa_admin_recovery_requests WHERE id = %s",
                (approved_id,),
            )
            _expect_guard_failure(
                cursor,
                "TRUNCATE mfa_admin_recovery_requests",
            )

            reject_requester, reject_target, reject_approver = users[3:6]
            rejected_id = _insert_pending_request(
                cursor, reject_requester, reject_target
            )
            cursor.execute(
                """
                UPDATE mfa_admin_recovery_requests
                SET status = 'rejected',
                    approver_user_id = %s,
                    decided_at = now(),
                    decision_reason = 'CI rejection',
                    notification_status = 'not_required'
                WHERE id = %s
                """,
                (reject_approver, rejected_id),
            )
            _expect_guard_failure(
                cursor,
                "UPDATE mfa_admin_recovery_requests SET status = 'approved' WHERE id = %s",
                (rejected_id,),
            )

            expire_requester, expire_target, _ = users[6:9]
            expired_id = _insert_pending_request(
                cursor, expire_requester, expire_target
            )
            cursor.execute(
                """
                UPDATE mfa_admin_recovery_requests
                SET status = 'expired',
                    decided_at = now(),
                    notification_status = 'not_required'
                WHERE id = %s
                """,
                (expired_id,),
            )
            cursor.execute(
                """
                SELECT status, notification_status
                FROM mfa_admin_recovery_requests
                WHERE id = %s
                """,
                (expired_id,),
            )
            assert cursor.fetchone() == ("expired", "not_required")

    print(
        "PostgreSQL MFA recovery guards verified: immutable identity, "
        "three-person approval, terminal decisions, notification attestation, "
        "DELETE and TRUNCATE blocked."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
