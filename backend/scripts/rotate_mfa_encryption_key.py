"""Re-encrypt persisted TOTP secrets under the active MFA key.

Safe by default: without --apply this performs a read-only verification pass.
Run only after every application instance supports the active+previous key ring.
"""
from __future__ import annotations

import argparse
import sys

from sqlalchemy import select

from app.core.audit import log_audit
from app.core.config import settings
from app.db.session import SessionLocal
from app.models.user_mfa import UserMFA
from app.services.mfa_crypto import decrypt_totp_secret, encrypt_totp_secret


def rotate_mfa_encryption_key(*, apply: bool = False) -> int:
    if apply and not settings.mfa_encryption_key_previous.strip():
        raise RuntimeError(
            "Refusing key rotation: configure the old key in "
            "MFA_ENCRYPTION_KEY_PREVIOUS before applying."
        )

    db = SessionLocal()
    try:
        credentials = db.execute(
            select(UserMFA)
            .where(UserMFA.secret_encrypted.is_not(None))
            .order_by(UserMFA.user_id)
        )
        if apply:
            statement = statement.with_for_update()
        credentials = db.execute(statement).scalars().all()

        for credential in credentials:
            plaintext = decrypt_totp_secret(credential.secret_encrypted or "")
            if apply:
                credential.secret_encrypted = encrypt_totp_secret(plaintext)

        count = len(credentials)
        if apply:
            db.commit()
            try:
                log_audit(
                    user_id="system",
                    action_type="mfa_encryption_key_rotation",
                    details=f"Re-encrypted {count} stored MFA secrets under the active key.",
                )
            except Exception:
                print(
                    "CRITICAL: key rotation committed, but the audit event could not be persisted.",
                    file=sys.stderr,
                )
                raise
        else:
            db.rollback()
        return count
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Commit re-encryption. Without this flag, only verify decryptability.",
    )
    args = parser.parse_args()
    try:
        count = rotate_mfa_encryption_key(apply=args.apply)
    except Exception as exc:
        print(f"MFA key rotation failed: {exc}", file=sys.stderr)
        return 1

    mode = "Re-encrypted" if args.apply else "Verified"
    print(f"{mode} {count} stored MFA secret record(s).")
    if not args.apply:
        print("Read-only verification only. Add --apply to commit re-encryption.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
