"""Persistence boundary for specimen registration and append-only custody events."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.domain.specimen_workflow import event_digest
from app.models.custody_event import CustodyEvent
from app.models.specimen import Specimen, SpecimenType
from app.models.user import User


class SpecimenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def find_registration(self, idempotency_key: str) -> Specimen | None:
        return (
            self.db.query(Specimen)
            .filter(Specimen.registration_idempotency_key == idempotency_key)
            .first()
        )

    def find_active_type(self, specimen_type_id: str) -> SpecimenType | None:
        return (
            self.db.query(SpecimenType)
            .filter(
                SpecimenType.id == specimen_type_id,
                SpecimenType.is_active.is_(True),
            )
            .first()
        )

    def add(self, specimen: Specimen) -> None:
        self.db.add(specimen)

    def flush(self) -> None:
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()

    def refresh(self, specimen: Specimen) -> None:
        self.db.refresh(specimen)


class CustodyEventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def append(
        self,
        *,
        specimen: Specimen,
        actor: User,
        event_type: str,
        from_state: str,
        to_state: str,
        idempotency_key: str,
        occurred_at: datetime,
        to_org_id: str,
        request_id: str = "",
    ) -> CustodyEvent:
        def matches_existing(row: CustodyEvent) -> bool:
            try:
                metadata = json.loads(row.metadata_json or "{}")
            except (TypeError, json.JSONDecodeError):
                return False
            return (
                row.sample_id == str(specimen.id)
                and row.actor_id == str(actor.id)
                and row.event_type == event_type
                and row.from_state == from_state
                and row.to_state == to_state
                and row.shipment_id is None
                and row.from_organization_id is None
                and row.to_organization_id == to_org_id
                and row.occurred_at == occurred_at
                and row.reason == ""
                and metadata == {"request_id": request_id}
            )

        duplicate = (
            self.db.query(CustodyEvent)
            .filter(CustodyEvent.idempotency_key == idempotency_key)
            .first()
        )
        if duplicate:
            if matches_existing(duplicate):
                return duplicate
            raise ConflictError("مفتاح العملية مستخدم سابقاً لحدث مختلف")

        previous = (
            self.db.query(CustodyEvent)
            .filter(CustodyEvent.sample_id == str(specimen.id))
            .order_by(CustodyEvent.created_at.desc(), CustodyEvent.id.desc())
            .first()
        )
        previous_hash = previous.event_hash if previous else ""
        metadata = {"request_id": request_id}
        body = {
            "specimen_id": str(specimen.id),
            "event_type": event_type,
            "actor_id": str(actor.id),
            "from_state": from_state,
            "to_state": to_state,
            "occurred_at_utc": occurred_at.isoformat(),
            "shipment_id": "",
            "from_organization_id": "",
            "to_organization_id": to_org_id,
            "reason": "",
            "metadata": metadata,
        }
        event = CustodyEvent(
            sample_id=str(specimen.id),
            shipment_id=None,
            from_organization_id=None,
            to_organization_id=to_org_id,
            actor_id=str(actor.id),
            event_type=event_type,
            from_state=from_state,
            to_state=to_state,
            occurred_at=occurred_at,
            idempotency_key=idempotency_key,
            reason="",
            previous_event_hash=previous_hash,
            event_hash=event_digest(body, previous_hash),
            metadata_json=json.dumps(metadata, ensure_ascii=False),
        )
        try:
            with self.db.begin_nested():
                self.db.add(event)
                self.db.flush()
        except IntegrityError as exc:
            duplicate = (
                self.db.query(CustodyEvent)
                .filter(CustodyEvent.idempotency_key == idempotency_key)
                .first()
            )
            if duplicate and matches_existing(duplicate):
                return duplicate
            if duplicate:
                raise ConflictError("مفتاح العملية مستخدم بالتزامن لحدث مختلف") from exc
            raise
        return event
