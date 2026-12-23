"""Seed reviewed-before-use NBS and PHC form drafts.

Revision ID: d9e4c7a1b6f2
Revises: c53a7d19e804
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op

revision = "d9e4c7a1b6f2"
down_revision = "c53a7d19e804"
branch_labels = None
depends_on = None

NAMESPACE = uuid.UUID("8b7d6c5a-4f3e-2d1c-0b9a-8e7d6c5b4a39")


def _field(key: str, label: str, kind: str = "text", required: bool = False, options=None):
    result = {"key": key, "label": label, "type": kind, "required": required}
    if options is not None:
        result["options"] = options
    return result


TEMPLATES = [
    {
        "code": "NBS-001",
        "title": "غربلة حديثي الولادة — جمع بطاقة DBS",
        "category": "newborn_screening",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("birth_datetime", "تاريخ ووقت الولادة", "datetime", True),
            _field("collection_datetime", "تاريخ ووقت جمع العينة", "datetime", True),
            _field("gestational_age_weeks", "عمر الحمل بالأسابيع", "number"),
            _field("birth_weight_grams", "وزن الولادة بالغرام", "number"),
            _field("preterm_status", "ولادة مبكرة", "boolean", True),
            _field("prior_transfusion", "وجود نقل دم قبل الجمع", "boolean", True),
            _field("transfusion_date", "تاريخ نقل الدم إن وجد", "date"),
            _field("dbs_card_code", "رمز بطاقة DBS", required=True),
            _field("dbs_card_lot", "تشغيلة بطاقة DBS"),
            _field("dbs_card_expiry", "تاريخ انتهاء البطاقة", "date"),
            _field("collector_code", "رمز جامع العينة", required=True),
            _field("collection_site_code", "رمز موقع الجمع", required=True),
        ]},
    },
    {
        "code": "NBS-002",
        "title": "غربلة حديثي الولادة — تقييم جودة بطاقة DBS",
        "category": "newborn_screening",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("specimen_no", "رقم العينة", required=True),
            _field("spot_count", "عدد البقع المسجلة", "number", True),
            _field("card_quality", "تقييم جودة البطاقة", "select", True,
                   ["acceptable", "insufficient", "layered", "clotted", "contaminated", "damaged"]),
            _field("drying_status", "حالة التجفيف", "select", True,
                   ["complete", "incomplete", "unknown"]),
            _field("receiver_code", "رمز مستلم العينة", required=True),
            _field("received_datetime", "تاريخ ووقت الاستلام", "datetime", True),
            _field("quality_notes", "ملاحظات الجودة"),
        ]},
    },
    {
        "code": "NBS-003",
        "title": "غربلة حديثي الولادة — طلب إعادة جمع",
        "category": "newborn_screening",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("specimen_no", "رقم العينة السابقة", required=True),
            _field("repeat_reason", "سبب طلب إعادة الجمع", "select", True,
                   ["insufficient_spot", "poor_quality", "delayed_transport", "damaged_card", "incomplete_data", "other"]),
            _field("requested_by_code", "رمز طالب إعادة الجمع", required=True),
            _field("requested_at", "تاريخ ووقت الطلب", "datetime", True),
            _field("follow_up_notes", "ملاحظات المتابعة"),
        ]},
    },
    {
        "code": "PHC-001",
        "title": "الرعاية الصحية الأولية — طلب فحص وإحالة عينة",
        "category": "primary_health_care",
        "schema": {"fields": [
            _field("local_reference", "المعرف المرجعي المحلي", required=True),
            _field("order_ref", "رقم طلب الفحص", required=True),
            _field("specimen_type_code", "رمز نوع العينة", required=True),
            _field("test_code", "رمز الفحص حسب دليل المختبر", required=True),
            _field("collection_datetime", "تاريخ ووقت الجمع", "datetime", True),
            _field("collector_code", "رمز جامع العينة", required=True),
            _field("priority", "الأولوية", "select", True, ["routine", "urgent", "critical"]),
            _field("clinical_notes", "ملاحظات سريرية لازمة للفحص"),
        ]},
    },
    {
        "code": "PHC-002",
        "title": "الرعاية الصحية الأولية — عدم مطابقة العينة",
        "category": "primary_health_care",
        "schema": {"fields": [
            _field("specimen_no", "رقم العينة", required=True),
            _field("nonconformity_reason", "سبب عدم المطابقة", "select", True,
                   ["incorrect_container", "insufficient_volume", "leakage", "unsuitable_condition", "missing_identifier", "delayed_transport", "temperature_excursion", "other"]),
            _field("action_taken", "الإجراء المتخذ", "select", True,
                   ["accept_after_review", "reject", "request_recollection", "quarantine"]),
            _field("reviewer_code", "رمز المراجع المختبري", required=True),
            _field("reviewed_at", "تاريخ ووقت المراجعة", "datetime", True),
            _field("nonconformity_notes", "ملاحظات"),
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
    # Never remove a draft that was published or used after the migration.
    op.execute(
        sa.text(
            """
            DELETE FROM specimen_form_templates
            WHERE code IN ('NBS-001', 'NBS-002', 'NBS-003', 'PHC-001', 'PHC-002')
              AND created_by = 'system'
              AND status = 'draft'
              AND NOT EXISTS (
                  SELECT 1 FROM specimen_form_submissions s
                  WHERE s.template_id = specimen_form_templates.id
              )
            """
        )
    )
