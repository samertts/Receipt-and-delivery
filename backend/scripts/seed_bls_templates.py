"""Insert initial BLS-Track form templates as drafts only.

Run from the backend directory after applying Alembic migrations:
    python scripts/seed_bls_templates.py

Templates are deliberately not published. A laboratory/public-health authority
must review and approve each form before operational use.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.db.session import SessionLocal  # noqa: E402
from app.models.specimen import FormTemplate  # noqa: E402


def main() -> int:
    source = BACKEND_ROOT / "app" / "data" / "bls_default_templates.json"
    templates = json.loads(source.read_text(encoding="utf-8"))
    db = SessionLocal()
    inserted = 0
    skipped = 0
    try:
        for definition in templates:
            exists = db.query(FormTemplate).filter(
                FormTemplate.code == definition["code"],
                FormTemplate.version == 1,
                FormTemplate.organization_scope_id.is_(None),
            ).first()
            if exists:
                skipped += 1
                continue
            db.add(
                FormTemplate(
                    code=definition["code"],
                    title=definition["title"],
                    category=definition["category"],
                    version=1,
                    schema_json=json.dumps(
                        definition["schema"],
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                    status="draft",
                    organization_scope_id=None,
                    created_by="system-seed",
                )
            )
            inserted += 1
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    print(f"Inserted draft templates: {inserted}; already present: {skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
