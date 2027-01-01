"""Application service for the global BLS specimen-type catalog."""

from __future__ import annotations

import json
from typing import Any

from fastapi import Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.exceptions import ConflictError, NotFoundError
from app.models.specimen import SpecimenType
from app.models.user import User
from app.repositories.specimen_catalog_repository import SpecimenCatalogRepository
from app.schemas.specimens import SpecimenTypeCreate


class SpecimenCatalogService:
    """Own catalog persistence, uniqueness and audit boundaries."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = SpecimenCatalogRepository(db)

    def list_types(self) -> list[SpecimenType]:
        return self.repository.list_all()

    def create_type(
        self,
        *,
        payload: SpecimenTypeCreate,
        actor: User,
        request: Request,
    ) -> SpecimenType:
        if self.repository.find_by_code(payload.code):
            raise ConflictError("رمز نوع العينة موجود مسبقاً")

        specimen_type = SpecimenType(
            code=payload.code,
            name=payload.name,
            category=payload.category,
            matrix=payload.matrix,
            container_type=payload.container_type,
            transport_temp_min_c=payload.transport_temp_min_c,
            transport_temp_max_c=payload.transport_temp_max_c,
            max_transport_minutes=payload.max_transport_minutes,
            requires_temperature_record=payload.requires_temperature_record,
            handling_instructions=payload.handling_instructions,
            acceptance_rules_json=json.dumps(
                payload.acceptance_rules, ensure_ascii=False, sort_keys=True
            ),
            created_by=str(actor.id),
        )
        self.repository.add(specimen_type)
        try:
            self.repository.flush()
        except IntegrityError as exc:
            self.repository.rollback()
            # The unique database constraint remains authoritative if two
            # requests race after the preflight lookup.
            raise ConflictError("رمز نوع العينة موجود مسبقاً") from exc

        log_audit(
            user_id=str(actor.id),
            action_type="specimen_type_created",
            request=request,
            details=f"Created global specimen type {specimen_type.code}.",
            changes_json=json.dumps(
                {
                    "specimen_type_id": str(specimen_type.id),
                    "code": specimen_type.code,
                    "category": specimen_type.category,
                    "matrix": specimen_type.matrix,
                },
                ensure_ascii=False,
                sort_keys=True,
            ),
            db=self.db,
        )
        self.repository.refresh(specimen_type)
        return specimen_type

    def set_active(
        self,
        *,
        type_id: str,
        is_active: bool,
        actor: User,
        request: Request,
    ) -> SpecimenType:
        specimen_type = self.repository.get_for_update(type_id)
        if specimen_type is None:
            raise NotFoundError("نوع العينة غير موجود")

        previous_status = bool(specimen_type.is_active)
        next_status = bool(is_active)
        if previous_status != next_status:
            specimen_type.is_active = next_status
            log_audit(
                user_id=str(actor.id),
                action_type="specimen_type_status_changed",
                request=request,
                details=f"Changed global specimen type {specimen_type.code} active status.",
                changes_json=json.dumps(
                    {
                        "specimen_type_id": str(specimen_type.id),
                        "code": specimen_type.code,
                        "is_active_before": previous_status,
                        "is_active_after": next_status,
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                db=self.db,
            )
        else:
            # Do not write a duplicate audit record for a no-op status request.
            self.repository.refresh(specimen_type)

        return specimen_type
