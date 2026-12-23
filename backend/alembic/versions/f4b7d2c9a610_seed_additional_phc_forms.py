"""Seed additional PHC specimen collection and surveillance drafts.

Revision ID: f4b7d2c9a610
Revises: e21b6c9a4d70
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op

revision = "f4b7d2c9a610"
down_revision = "e21b6c9a4d70"
branch_labels = None
depends_on = None

NAMESPACE = uuid.UUID("3f8c7d4e-1a2b-4c5d-9e0f-1a2b3c4d5e6f")


def _field(key: str, label: str, kind: str = "text", required: bool = False, options=None):
    result = {"key": key, "label": label, "type": kind, "required": required}
    if options is not None:
        result["options"] = options
    return result


TEMPLATES = [
    {
        "code": "PHC-003",
        "title": "الرعاية الصحية الأولية — جمع عينة الدم",
        "category": "primary_health_care",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("tube_type", "نوع الأنبوب", "select", True,
                   ["EDTA", "serum", "citrate", "heparin", "other"]),
            _field("collection_datetime", "تاريخ ووقت الجمع", "datetime", True),
            _field("collection_site", "رمز موقع الجمع", required=True),
            _field("hemolysis_observed", "ملاحظة انحلال دم ظاهر", "boolean"),
            _field("collector_code", "رمز جامع العينة", required=True),
        ]},
    },
    {
        "code": "PHC-004",
        "title": "الرعاية الصحية الأولية — جمع عينة البول",
        "category": "primary_health_care",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("collection_method", "طريقة الجمع", "select", True,
                   ["midstream", "catheter", "bag", "other"]),
            _field("collection_datetime", "تاريخ ووقت الجمع", "datetime", True),
            _field("container_sealed", "إحكام غلق الحاوية", "boolean", True),
            _field("visible_contamination", "وجود تلوث ظاهر", "boolean"),
        ]},
    },
    {
        "code": "PHC-005",
        "title": "الرعاية الصحية الأولية — جمع عينة البراز",
        "category": "primary_health_care",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("collection_datetime", "تاريخ ووقت الجمع", "datetime", True),
            _field("container_type", "نوع الحاوية", required=True),
            _field("preservative_used", "استخدام مادة حافظة", "boolean"),
            _field("visible_contamination", "وجود تلوث ظاهر", "boolean"),
        ]},
    },
    {
        "code": "PHC-006",
        "title": "الرعاية الصحية الأولية — جمع عينة القشع",
        "category": "primary_health_care",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("specimen_sequence", "تسلسل العينة", "select", True,
                   ["spot", "morning", "second_morning", "other"]),
            _field("collection_datetime", "تاريخ ووقت الجمع", "datetime", True),
            _field("container_sealed", "إحكام غلق الحاوية", "boolean", True),
            _field("leakage_observed", "وجود تسرب", "boolean"),
            _field("program_ref", "رمز البرنامج أو الإحالة"),
        ]},
    },
    {
        "code": "PHC-007",
        "title": "الرعاية الصحية الأولية — جمع المسحات",
        "category": "primary_health_care",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("swab_site", "موضع المسحة", "select", True,
                   ["throat", "nasal", "nasopharyngeal", "wound", "other"]),
            _field("collection_datetime", "تاريخ ووقت الجمع", "datetime", True),
            _field("transport_medium", "وسط النقل"),
            _field("leakage_observed", "وجود تسرب", "boolean"),
        ]},
    },
    {
        "code": "PHC-008",
        "title": "الترصد الوبائي — إحالة عينة من الرعاية الأولية",
        "category": "communicable_disease_surveillance",
        "schema": {"fields": [
            _field("surveillance_event_ref", "مرجع حدث الترصد", required=True),
            _field("local_patient_ref", "المعرف المرجعي المحلي", required=True),
            _field("suspected_disease_code", "رمز المرض المشتبه به", required=True),
            _field("collection_datetime", "تاريخ ووقت الجمع", "datetime", True),
            _field("specimen_site", "موضع العينة", required=True),
            _field("urgent_referral", "إحالة عاجلة", "boolean", True),
        ]},
    },
]


def upgrade() -> None:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for template in TEMPLATES:
        statement = sa.text(
            """
            INSERT INTO specimen_form_templates
                (id, code, title, category, version, schema_json, status,
                 organization_scope_id, created_by, approved_by, approved_at,
                 created_at, updated_at)
            VALUES
                (:id, :code, :title, :category, 1, :schema_json, 'draft',
                 NULL, 'system', '', NULL, :created_at, :updated_at)
            ON CONFLICT (code, version) DO NOTHING
            """
        ).bindparams(
            sa.bindparam(
                "id",
                value=str(uuid.uuid5(NAMESPACE, template["code"])),
                type_=sa.Uuid(as_uuid=False),
                literal_execute=True,
            ),
            sa.bindparam("code", value=template["code"], type_=sa.String(40), literal_execute=True),
            sa.bindparam("title", value=template["title"], type_=sa.String(200), literal_execute=True),
            sa.bindparam("category", value=template["category"], type_=sa.String(64), literal_execute=True),
            sa.bindparam(
                "schema_json",
                value=json.dumps(template["schema"], ensure_ascii=False, separators=(",", ":")),
                type_=sa.Text(),
                literal_execute=True,
            ),
            sa.bindparam("created_at", value=now, type_=sa.DateTime(), literal_execute=True),
            sa.bindparam("updated_at", value=now, type_=sa.DateTime(), literal_execute=True),
        )
        op.execute(statement)


def downgrade() -> None:
    # Do not remove forms that were published or used after migration.
    op.execute(
        sa.text(
            """
            DELETE FROM specimen_form_templates
            WHERE code IN ('PHC-003', 'PHC-004', 'PHC-005', 'PHC-006', 'PHC-007', 'PHC-008')
              AND created_by = 'system'
              AND status = 'draft'
              AND NOT EXISTS (
                  SELECT 1 FROM specimen_form_submissions s
                  WHERE s.template_id = specimen_form_templates.id
              )
            """
        )
    )
