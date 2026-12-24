from app.models.organization import Organization
from app.models.transaction import Transaction
from app.models.user import User
from app.services.notification_service import transaction_notification_recipients
from app.services.security import hash_password


def _organization(db, code, parent_id=None):
    item = Organization(
        name=f"Facility {code}",
        code=code,
        org_type="health_center",
        facility_level="primary",
        status="active",
        parent_organization_id=parent_id,
    )
    db.add(item)
    db.flush()
    return item


def _user(db, username, role, organization_id=None):
    item = User(
        username=username,
        full_name=username,
        password_hash=hash_password("Notify@123"),
        role=role,
        status="active",
        organization_id=organization_id,
    )
    db.add(item)
    db.flush()
    return item


def test_transaction_notifications_are_limited_to_relevant_facility_scope(db):
    directorate = _organization(db, "NTF-DIR")
    facility = _organization(db, "NTF-FAC", str(directorate.id))
    unrelated = _organization(db, "NTF-OTHER")
    receiver = _organization(db, "NTF-RECEIVER")

    transaction = Transaction(
        transaction_no="NTF-TX-001",
        transaction_type="specimen_transfer",
        sender_organization_id=str(facility.id),
        receiver_organization_id=str(receiver.id),
        sender_name="Sender",
        receiver_name="Receiver",
        transaction_date="2026-12-24",
        status="draft",
    )
    db.add(transaction)

    supervisor = _user(db, "notify_supervisor", "supervisor", str(directorate.id))
    facility_user = _user(db, "notify_facility", "user", str(facility.id))
    receiver_user = _user(db, "notify_receiver", "user", str(receiver.id))
    unrelated_user = _user(db, "notify_unrelated", "user", str(unrelated.id))
    admin = _user(db, "notify_admin", "admin")
    auditor = _user(db, "notify_auditor", "auditor", str(directorate.id))
    db.commit()

    recipients = transaction_notification_recipients(db, transaction)

    assert recipients == {
        str(supervisor.id),
        str(facility_user.id),
        str(receiver_user.id),
        str(admin.id),
        str(auditor.id),
    }
    assert str(unrelated_user.id) not in recipients
