from app.api.v1.dashboard import dashboard_summary
from app.api.v1.reports import _report_data
from app.models.organization import Organization
from app.models.transaction import Transaction
from app.models.user import User
from app.services.security import hash_password


def _organization(db, code):
    item = Organization(
        name=f"Facility {code}",
        code=code,
        org_type="health_center",
        facility_level="primary",
        status="active",
    )
    db.add(item)
    db.flush()
    return item


def _transaction(db, sender, receiver, number):
    item = Transaction(
        transaction_no=number,
        transaction_type="specimen_transfer",
        sender_organization_id=str(sender.id),
        receiver_organization_id=str(receiver.id),
        sender_name=f"Sender {number}",
        receiver_name=f"Receiver {number}",
        transaction_date="2026-12-24",
        status="draft",
    )
    db.add(item)
    db.flush()
    return item


def _supervisor(db, organization):
    user = User(
        username="analytics_scope_supervisor",
        full_name="Scoped Supervisor",
        password_hash=hash_password("Supervisor@123"),
        role="supervisor",
        status="active",
        organization_id=str(organization.id),
    )
    db.add(user)
    db.commit()
    return user


def test_report_summary_excludes_transactions_outside_supervisor_scope(db):
    facility_a = _organization(db, "RPT-A")
    facility_b = _organization(db, "RPT-B")
    facility_c = _organization(db, "RPT-C")
    facility_d = _organization(db, "RPT-D")
    visible = _transaction(db, facility_a, facility_b, "RPT-TX-001")
    _transaction(db, facility_c, facility_d, "RPT-TX-002")
    supervisor = _supervisor(db, facility_a)

    report = _report_data(
        db,
        start_date=None,
        end_date=None,
        status="",
        transaction_type="",
        current_user=supervisor,
    )

    assert report["summary"]["total"] == 1
    assert [item.transaction_no for item in report["transactions"]] == [
        visible.transaction_no
    ]


def test_dashboard_metrics_and_recent_activity_are_scoped(db):
    facility_a = _organization(db, "DASH-A")
    facility_b = _organization(db, "DASH-B")
    facility_c = _organization(db, "DASH-C")
    facility_d = _organization(db, "DASH-D")
    visible = _transaction(db, facility_a, facility_b, "DASH-TX-001")
    _transaction(db, facility_c, facility_d, "DASH-TX-002")
    supervisor = _supervisor(db, facility_a)

    response = dashboard_summary(days=7, db=db, current_user=supervisor)
    data = response["data"]

    assert data["summary"]["total_transactions"] == 1
    assert data["summary"]["total_organizations"] == 1
    assert [
        item["transaction_no"] for item in data["recent_transactions"]
    ] == [visible.transaction_no]
