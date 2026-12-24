"""Application boundary for administrative-order archive persistence."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.administrative_order_document import AdministrativeOrderDocument
from app.repositories.administrative_order_repository import AdministrativeOrderRepository


class AdministrativeOrderService:
    def __init__(self, db: Session) -> None:
        self.repository = AdministrativeOrderRepository(db)

    def store(self, document: AdministrativeOrderDocument) -> AdministrativeOrderDocument:
        self.repository.add(document)
        self.repository.commit()
        self.repository.refresh(document)
        return document

    def add(self, document: AdministrativeOrderDocument) -> None:
        self.repository.add(document)

    def flush(self) -> None:
        self.repository.flush()

    def rollback(self) -> None:
        self.repository.rollback()

    def get(self, document_id: str) -> AdministrativeOrderDocument | None:
        return self.repository.get(document_id)

    def list_for_employee(self, employee_id: str) -> list[AdministrativeOrderDocument]:
        return self.repository.list_for_employee(employee_id)

    def list_for_organization(self, organization_id: str) -> list[AdministrativeOrderDocument]:
        return self.repository.list_for_organization(organization_id)
