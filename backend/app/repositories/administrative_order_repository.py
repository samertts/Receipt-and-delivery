"""Repository for immutable administrative-order archive metadata."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.administrative_order_document import AdministrativeOrderDocument


class AdministrativeOrderRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, document: AdministrativeOrderDocument) -> None:
        self.db.add(document)

    def flush(self) -> None:
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()

    def refresh(self, document: AdministrativeOrderDocument) -> None:
        self.db.refresh(document)

    def get(self, document_id: str) -> AdministrativeOrderDocument | None:
        return (
            self.db.query(AdministrativeOrderDocument)
            .filter(AdministrativeOrderDocument.id == document_id)
            .first()
        )

    def list_for_employee(self, employee_id: str) -> list[AdministrativeOrderDocument]:
        return (
            self.db.query(AdministrativeOrderDocument)
            .filter(AdministrativeOrderDocument.employee_id == employee_id)
            .order_by(AdministrativeOrderDocument.created_at.desc())
            .all()
        )

    def list_for_organization(self, organization_id: str) -> list[AdministrativeOrderDocument]:
        return (
            self.db.query(AdministrativeOrderDocument)
            .filter(AdministrativeOrderDocument.organization_id == organization_id)
            .order_by(AdministrativeOrderDocument.created_at.desc())
            .all()
        )
