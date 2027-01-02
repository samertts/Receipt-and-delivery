import pytest

from app.domain.specimen_workflow import (
    SpecimenStatus,
    event_digest,
    validate_form_definition,
    validate_form_payload,
    validate_temperature,
    validate_transition,
)


def test_specimen_transition_rejects_skip_from_collection_to_transit():
    with pytest.raises(ValueError, match="انتقال غير مسموح"):
        validate_transition(SpecimenStatus.COLLECTED, SpecimenStatus.IN_TRANSIT)


def test_specimen_rejection_requires_reason():
    with pytest.raises(ValueError, match="سبب الإجراء مطلوب"):
        validate_transition(SpecimenStatus.RECEIVED, SpecimenStatus.REJECTED)
    validate_transition(SpecimenStatus.RECEIVED, SpecimenStatus.REJECTED, "غير مطابق")


def test_quarantine_can_be_accepted_after_authorized_review():
    validate_transition(SpecimenStatus.QUARANTINED, SpecimenStatus.ACCEPTED)


def test_temperature_validation_is_fail_closed():
    assert validate_temperature(4.0, 2.0, 8.0, required=True)
    assert not validate_temperature(12.0, 2.0, 8.0, required=True)
    with pytest.raises(ValueError, match="مطلوبة"):
        validate_temperature(None, 2.0, 8.0, required=True)


def test_form_definition_rejects_duplicate_keys_and_unknown_types():
    with pytest.raises(ValueError, match="مكرر"):
        validate_form_definition({"fields": [
            {"key": "birth_date", "label": "تاريخ الولادة", "type": "date"},
            {"key": "birth_date", "label": "تاريخ آخر", "type": "date"},
        ]})
    with pytest.raises(ValueError, match="نوع الحقل"):
        validate_form_definition({"fields": [
            {"key": "raw_html", "label": "HTML", "type": "html"},
        ]})


def test_form_payload_requires_fields_and_rejects_unknown_fields():
    schema = {"fields": [
        {"key": "birth_weight_g", "label": "وزن الولادة بالغرام", "type": "number", "required": True},
        {"key": "feeding_method", "label": "طريقة التغذية", "type": "select", "options": ["breast", "formula"]},
    ]}
    with pytest.raises(ValueError, match="الحقل مطلوب"):
        validate_form_payload(schema, {})
    with pytest.raises(ValueError, match="غير معرفة"):
        validate_form_payload(schema, {"birth_weight_g": 3200, "other": True})
    validate_form_payload(schema, {"birth_weight_g": 3200, "feeding_method": "formula"})


def test_event_hash_changes_when_event_or_previous_hash_changes():
    event = {"specimen_id": "SP-1", "to_state": "received"}
    digest = event_digest(event)
    assert digest == event_digest(event)
    assert digest != event_digest({"specimen_id": "SP-1", "to_state": "rejected"})
    assert digest != event_digest(event, "previous")



def test_form_datetime_fields_require_timezone():
    import pytest
    from app.domain.specimen_workflow import validate_form_payload

    schema = {
        "fields": [{
            "key": "collection_datetime",
            "label": "وقت الجمع",
            "type": "datetime",
            "required": True,
        }]
    }
    with pytest.raises(ValueError, match="المنطقة الزمنية"):
        validate_form_payload(schema, {"collection_datetime": "2026-12-23T12:30"})
    validate_form_payload(
        schema,
        {"collection_datetime": "2026-12-23T09:30:00+00:00"},
    )
