import threading
from typing import Optional

from sqlalchemy import text

from app.core.logging import logger
from app.db.session import SessionLocal
from app.models.audit_log import AuditLog
from fastapi import Request
from sqlalchemy.orm import Session

_audit_lock = threading.Lock()


def _legacy_entry_hash(entry: AuditLog) -> str:
    return AuditLog.compute_hash(
        str(entry.id),
        entry.user_id,
        entry.action_type,
        entry.ip_address,
        entry.details,
        entry.prev_hash or "",
    )


def _get_prev_hash(db: Session) -> str:
    prev = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .first()
    )
    if prev is None:
        return ""
    # New rows link to the full-entry digest. Historical immutable rows retain
    # their legacy digest so the existing chain remains verifiable.
    return prev.entry_hash or _legacy_entry_hash(prev)


def log_audit(
    user_id: str,
    action_type: str,
    request: Optional[Request] = None,
    details: str = "",
    changes_json: str = "",
    db: Optional[Session] = None,
) -> None:
    ip_address = request.client.host if request and request.client else "unknown"
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True
    try:
        with _audit_lock:
            if db.get_bind().dialect.name == "postgresql":
                db.execute(
                    text(
                        "SELECT pg_advisory_xact_lock("
                        "hashtextextended('BLS_AUDIT_HASH_CHAIN', 0))"
                    )
                )
            prev_hash = _get_prev_hash(db)
            audit = AuditLog(
                user_id=user_id,
                action_type=action_type,
                ip_address=ip_address,
                details=details,
                changes_json=changes_json,
                prev_hash=prev_hash,
            )
            db.add(audit)
            # UUID and timestamp defaults must be materialized before hashing.
            db.flush()
            audit.entry_hash = AuditLog.compute_entry_hash(audit)
            db.commit()
        logger.info(
            f"Audit: {action_type} by user {user_id}",
            extra={"user_id": user_id, "ip_address": ip_address, "action": action_type},
        )
    except Exception:
        logger.exception("Failed to persist audit record; rolling back the associated operation")
        db.rollback()
        raise
    finally:
        if close_db:
            db.close()


def verify_audit_chain(db: Session) -> tuple[bool, int, str]:
    entries = (
        db.query(AuditLog).order_by(AuditLog.created_at.asc(), AuditLog.id.asc()).all()
    )
    expected_prev = ""
    for index, entry in enumerate(entries):
        if (entry.prev_hash or "") != expected_prev:
            return False, index, f"Previous-hash mismatch at row {entry.id}"

        if entry.entry_hash:
            calculated = AuditLog.compute_entry_hash(entry)
            if entry.entry_hash != calculated:
                return False, index, f"Entry-hash mismatch at row {entry.id}"
            expected_prev = entry.entry_hash
        else:
            # Legacy rows are checked with their original limited digest.
            expected_prev = _legacy_entry_hash(entry)

    return True, len(entries), f"Chain intact: {len(entries)} entries"
