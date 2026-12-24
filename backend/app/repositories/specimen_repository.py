"""Persistence boundary for specimen registration and append-only custody events."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import false, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.domain.specimen_workflow import event_digest
from app.models.custody_event import CustodyEvent
from app.models.specimen import ShipmentItem, Specimen, SpecimenShipment, SpecimenType
from app.models.user import User


class SpecimenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _visible_scope_clause(self, scope: set[str]):
        if not scope:
            return false()
        historical_event_ids = (
            self.db.query(CustodyEvent.sample_id)
            .filter(
                or_(
                    CustodyEvent.from_organization_id.in_(scope),
                    CustodyEvent.to_organization_id.in_(scope),
                )
            )
        )
        shipment_specimen_ids = (
            self.db.query(ShipmentItem.specimen_id)
            .join(
                SpecimenShipment,
                ShipmentItem.shipment_id == SpecimenShipment.id,
            )
            .filter(
                or_(
                    SpecimenShipment.sender_organization_id.in_(scope),
                    SpecimenShipment.receiver_organization_id.in_(scope),
                )
            )
        )
        return or_(
            Specimen.origin_organization_id.in_(scope),
            Specimen.current_organization_id.in_(scope),
            Specimen.id.in_(historical_event_ids),
            Specimen.id.in_(shipment_specimen_ids),
        )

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

    def list_visible(
        self,
        *,
        scope: set[str],
        status: str,
        search: str,
        page: int,
        limit: int,
    ) -> tuple[list[Specimen], int]:
        query = self.db.query(Specimen).filter(self._visible_scope_clause(scope))
        if status:
            query = query.filter(Specimen.status == status)
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    Specimen.specimen_no.ilike(pattern),
                    Specimen.order_ref.ilike(pattern),
                    Specimen.patient_ref.ilike(pattern),
                )
            )
        total = query.count()
        rows = (
            query.order_by(Specimen.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return rows, total

    def get_visible_by_barcode(self, barcode_value: str, scope: set[str]) -> Specimen | None:
        return (
            self.db.query(Specimen)
            .filter(
                or_(
                    Specimen.barcode_token == barcode_value,
                    Specimen.specimen_no == barcode_value,
                ),
                self._visible_scope_clause(scope),
            )
            .first()
        )

    def get_visible(self, specimen_id: str, scope: set[str]) -> Specimen | None:
        return (
            self.db.query(Specimen)
            .filter(
                Specimen.id == specimen_id,
                self._visible_scope_clause(scope),
            )
            .first()
        )


class CustodyEventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_specimen(self, specimen_id: str) -> list[CustodyEvent]:
        return (
            self.db.query(CustodyEvent)
            .filter(CustodyEvent.sample_id == specimen_id)
            .order_by(CustodyEvent.created_at.asc(), CustodyEvent.id.asc())
            .all()
        )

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
