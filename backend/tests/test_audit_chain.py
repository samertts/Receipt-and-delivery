from app.core.audit import log_audit, verify_audit_chain
from app.models.audit_log import AuditLog


def test_new_audit_entries_have_full_hash_and_monotonic_sequence(db):
    log_audit(
        user_id="audit-test-user",
        action_type="test_created",
        details="first",
        changes_json='{"state":"created"}',
        db=db,
    )
    log_audit(
        user_id="audit-test-user",
        action_type="test_updated",
        details="second",
        changes_json='{"state":"updated"}',
        db=db,
    )

    rows = db.query(AuditLog).order_by(AuditLog.chain_sequence.asc()).all()
    assert len(rows) == 2
    assert [row.chain_sequence for row in rows] == [1, 2]
    assert all(row.entry_hash and len(row.entry_hash) == 64 for row in rows)
    assert rows[1].prev_hash == rows[0].entry_hash
    assert verify_audit_chain(db)[0] is True


def test_audit_chain_detects_changes_json_tampering(db):
    log_audit(
        user_id="audit-test-user",
        action_type="specimen_exported",
        details="export",
        changes_json='{"record_count":1}',
        db=db,
    )
    entry = db.query(AuditLog).one()
    entry.changes_json = '{"record_count":999}'
    db.flush()

    valid, index, message = verify_audit_chain(db)
    assert valid is False
    assert index == 0
    assert "Entry-hash mismatch" in message


def test_audit_chain_detects_machine_name_tampering(db):
    log_audit(
        user_id="audit-test-user",
        action_type="specimen_received",
        details="receipt",
        db=db,
    )
    entry = db.query(AuditLog).one()
    entry.machine_name = "tampered-host"
    db.flush()

    valid, index, message = verify_audit_chain(db)
    assert valid is False
    assert index == 0
    assert "Entry-hash mismatch" in message


def test_legacy_audit_rows_remain_verifiable_and_new_rows_link_to_them(db):
    legacy = AuditLog(
        chain_sequence=1,
        user_id="legacy-user",
        action_type="legacy_action",
        ip_address="127.0.0.1",
        details="legacy record",
        machine_name="",
        changes_json='{"legacy":true}',
        prev_hash="",
        entry_hash=None,
    )
    db.add(legacy)
    db.flush()
    db.commit()

    legacy_digest = AuditLog.compute_hash(
        str(legacy.id),
        legacy.user_id,
        legacy.action_type,
        legacy.ip_address,
        legacy.details,
        legacy.prev_hash,
    )
    log_audit(
        user_id="new-user",
        action_type="new_action",
        details="new record",
        db=db,
    )

    rows = db.query(AuditLog).order_by(AuditLog.chain_sequence.asc()).all()
    assert [row.chain_sequence for row in rows] == [1, 2]
    assert rows[1].prev_hash == legacy_digest
    assert rows[1].entry_hash
    assert verify_audit_chain(db)[0] is True
