import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.common import TimestampMixin, UUIDMixin


class AuditLog(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("uq_audit_logs_chain_sequence", "chain_sequence", unique=True),
    )

    user_id: Mapped[str] = mapped_column(String(36), index=True)
    action_type: Mapped[str] = mapped_column(String(80), index=True)
    ip_address: Mapped[str] = mapped_column(String(64), index=True)
    details: Mapped[str] = mapped_column(Text, default="")
    machine_name: Mapped[str] = mapped_column(String(100), default="")
    changes_json: Mapped[str] = mapped_column(Text, default="")
    prev_hash: Mapped[str] = mapped_column(String(64), default="")
    chain_sequence: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    # Nullable only for immutable legacy rows written before full-entry hashing.
    entry_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)

    @staticmethod
    def compute_hash(
        entry_id: str,
        user_id: str,
        action_type: str,
        ip_address: str,
        details: str,
        prev_hash: str,
    ) -> str:
        """Legacy digest retained to verify immutable pre-upgrade audit rows."""
        raw = f"{entry_id}|{user_id}|{action_type}|{ip_address}|{details}|{prev_hash}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _canonical_timestamp(value: datetime | None) -> str:
        if value is None:
            return ""
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        else:
            value = value.astimezone(timezone.utc)
        return value.isoformat(timespec="microseconds")

    @classmethod
    def compute_entry_hash(cls, entry: "AuditLog") -> str:
        """Hash every security-relevant audit field using canonical JSON."""
        payload = {
            "chain_sequence": entry.chain_sequence,
            "id": str(entry.id),
            "created_at": cls._canonical_timestamp(entry.created_at),
            "updated_at": cls._canonical_timestamp(entry.updated_at),
            "user_id": entry.user_id or "",
            "action_type": entry.action_type or "",
            "ip_address": entry.ip_address or "",
            "details": entry.details or "",
            "machine_name": entry.machine_name or "",
            "changes_json": entry.changes_json or "",
            "prev_hash": entry.prev_hash or "",
        }
        encoded = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()
