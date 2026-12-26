from io import BytesIO

from openpyxl import load_workbook
from pypdf import PdfReader


def test_report_summary_returns_filtered_report_contract(client, admin_token):
    response = client.get(
        '/api/reports/summary',
        params={'status': 'approved'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )

    assert response.status_code == 200
    body = response.json()
    assert body['success'] is True
    assert body['data']['filters']['status'] == 'approved'
    assert body['data']['summary']['total'] == 0
    assert body['data']['transactions'] == []


def test_english_report_summary_and_excel_use_english_labels(client, admin_token):
    summary = client.get(
        '/api/reports/summary',
        params={'lang': 'en'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert summary.status_code == 200
    assert summary.json()['message'] == 'Report loaded successfully'

    response = client.get(
        '/api/reports/transactions.xlsx',
        params={'lang': 'en'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ['Transactions', 'Statistics']
    assert workbook['Transactions']['A1'].value == 'Transaction Report'
    assert workbook['Transactions']['A3'].value == 'Transaction number'
    assert workbook['Statistics']['A2'].value == 'Metric'


def test_excel_export_returns_a_readable_workbook(client, admin_token):
    response = client.get(
        '/api/reports/transactions.xlsx',
        headers={'Authorization': f'Bearer {admin_token}'},
    )

    assert response.status_code == 200
    assert response.headers['content-type'].startswith(
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ['المعاملات', 'الإحصائيات']


def test_pdf_export_returns_a_readable_pdf(client, admin_token):
    response = client.get(
        '/api/reports/transactions.pdf',
        headers={'Authorization': f'Bearer {admin_token}'},
    )

    assert response.status_code == 200
    assert response.headers['content-type'] == 'application/pdf'
    reader = PdfReader(BytesIO(response.content))
    assert len(reader.pages) == 1


def test_reports_are_scoped_to_supervisor_organization(client, db):
    from app.models.organization import Organization
    from app.models.transaction import Transaction
    from app.models.user import User
    from app.services.security import hash_password

    permitted = Organization(
        name="Permitted Report Facility",
        code="REPORT-PERMITTED",
        governorate="Babil",
        status="active",
    )
    outside = Organization(
        name="Outside Report Facility",
        code="REPORT-OUTSIDE",
        governorate="Babil",
        status="active",
    )
    db.add_all([permitted, outside])
    db.flush()
    db.add_all([
        Transaction(
            transaction_no="RPT-SCOPED-001",
            transaction_type="Specimen",
            sender_organization_id=str(permitted.id),
            receiver_organization_id=str(permitted.id),
            sender_name="Permitted Sender",
            receiver_name="Permitted Receiver",
            transaction_date="2026-12-24",
            status="draft",
        ),
        Transaction(
            transaction_no="RPT-OUTSIDE-001",
            transaction_type="Specimen",
            sender_organization_id=str(outside.id),
            receiver_organization_id=str(outside.id),
            sender_name="Outside Sender",
            receiver_name="Outside Receiver",
            transaction_date="2026-12-24",
            status="draft",
        ),
    ])
    supervisor = User(
        username="report-scope-supervisor",
        full_name="Report Scope Supervisor",
        password_hash=hash_password("ReportScope@123"),
        role="supervisor",
        status="active",
        organization_id=str(permitted.id),
    )
    db.add(supervisor)
    db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"username": "report-scope-supervisor", "password": "ReportScope@123"},
    )
    assert login.status_code == 200
    token = login.json().get("data", login.json())["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    summary = client.get("/api/reports/summary", headers=headers)
    assert summary.status_code == 200
    rows = summary.json()["data"]["transactions"]
    assert [row["transaction_no"] for row in rows] == ["RPT-SCOPED-001"]

    governorate = client.get(
        "/api/reports/governorate/Babil",
        params={"start_date": "2026-12-01", "end_date": "2026-12-31"},
        headers=headers,
    )
    assert governorate.status_code == 200
    governorate_body = governorate.json()
    governorate_data = governorate_body.get("data", governorate_body)
    institution_codes = {
        row["code"] for row in governorate_data["institutions"]
    }
    assert institution_codes == {"REPORT-PERMITTED"}


def test_system_admin_has_no_operational_report_data_scope(client, admin_token, db):
    from app.models.organization import Organization
    from app.models.transaction import Transaction

    organization = Organization(
        name="Admin Report Isolation Facility",
        code="ADMIN-REPORT-ISOLATION",
        governorate="Babil",
        status="active",
    )
    db.add(organization)
    db.flush()
    db.add(
        Transaction(
            transaction_no="ADMIN-REPORT-ISOLATION-001",
            transaction_type="Specimen",
            sender_organization_id=str(organization.id),
            receiver_organization_id=str(organization.id),
            sender_name="Private Sender",
            receiver_name="Private Receiver",
            transaction_date="2026-12-25",
            status="draft",
        )
    )
    db.commit()

    headers = {"Authorization": f"Bearer {admin_token}"}
    summary = client.get("/api/reports/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["data"]["summary"]["total"] == 0
    assert summary.json()["data"]["transactions"] == []

    governorate = client.get(
        "/api/reports/governorate/Babil",
        params={"start_date": "2026-12-01", "end_date": "2026-12-31"},
        headers=headers,
    )
    assert governorate.status_code == 200
    body = governorate.json().get("data", governorate.json())
    assert body["total_transactions"] == 0
    assert body["institutions"] == []
