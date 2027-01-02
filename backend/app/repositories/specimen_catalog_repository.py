"""Persistence boundary for the BLS specimen-type catalog."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.specimen import SpecimenType


class SpecimenCatalogRepository:
    """Repository for global specimen-type catalog reads and mutations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_all(self) -> list[SpecimenType]:
        return (
            self.db.query(SpecimenType)
            .order_by(SpecimenType.category.asc(), SpecimenType.name.asc())
            .all()
        )

    def find_by_code(self, code: str) -> SpecimenType | None:
        return self.db.query(SpecimenType).filter(SpecimenType.code == code).first()

    def get_for_update(self, type_id: str) -> SpecimenType | None:
        return (
            self.db.query(SpecimenType)
            .filter(SpecimenType.id == type_id)
            .with_for_update()
            .first()
        )

    def add(self, specimen_type: SpecimenType) -> None:
        self.db.add(specimen_type)

    def flush(self) -> None:
        self.db.flush()

    def refresh(self, specimen_type: SpecimenType) -> None:
        self.db.refresh(specimen_type)

    def rollback(self) -> None:
        self.db.rollback()
