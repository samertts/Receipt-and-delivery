from io import BytesIO

from openpyxl import load_workbook
from pypdf import PdfReader


def test_report_summary_returns_filtered_report_contract(client, transaction_supervisor_token):
    response = client.get(
        '/api/reports/summary',
        params={'status': 'approved'},
        headers={'Authorization': f'Bearer {transaction_supervisor_token}'},
    )

    assert response.status_code == 200
    body = response.json()
    assert body['success'] is True
    assert body['data']['filters']['status'] == 'approved'
    assert body['data']['summary']['total'] == 0
    assert body['data']['transactions'] == []


def test_english_report_summary_and_excel_use_english_labels(client, transaction_supervisor_token):
    summary = client.get(
        '/api/reports/summary',
        params={'lang': 'en'},
        headers={'Authorization': f'Bearer {transaction_supervisor_token}'},
    )
    assert summary.status_code == 200
    assert summary.json()['message'] == 'Report loaded successfully'

    response = client.get(
        '/api/reports/transactions.xlsx',
        params={'lang': 'en'},
        headers={'Authorization': f'Bearer {transaction_supervisor_token}'},
    )
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ['Transactions', 'Statistics']
    assert workbook['Transactions']['A1'].value == 'Transaction Report'
    assert workbook['Transactions']['A3'].value == 'Transaction number'
    assert workbook['Statistics']['A2'].value == 'Metric'


def test_excel_export_returns_a_readable_workbook(client, transaction_supervisor_token):
    response = client.get(
        '/api/reports/transactions.xlsx',
        headers={'Authorization': f'Bearer {transaction_supervisor_token}'},
    )

    assert response.status_code == 200
    assert response.headers['content-type'].startswith(
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ['المعاملات', 'الإحصائيات']


def test_pdf_export_returns_a_readable_pdf(client, transaction_supervisor_token):
    response = client.get(
        '/api/reports/transactions.pdf',
        headers={'Authorization': f'Bearer {transaction_supervisor_token}'},
    )

    assert response.status_code == 200
    assert response.headers['content-type'] == 'application/pdf'
    reader = PdfReader(BytesIO(response.content))
    assert len(reader.pages) == 1

def test_system_admin_reports_contain_no_transaction_rows(
    client, admin_token, transaction_supervisor_token
):
    payload = {
        "transaction_type": "Sample Receipt",
        "sender_organization_id": "00000000-0000-0000-0000-000000000001",
        "receiver_organization_id": "00000000-0000-0000-0000-000000000002",
        "sender_name": "Sender",
        "receiver_name": "Receiver",
        "transaction_date": "2026-05-27",
        "status": "draft",
        "items": [
            {
                "sample_type": "Serum",
                "total_count": 1,
                "valid_count": 1,
                "damaged_count": 0,
                "rejected_count": 0,
                "nonconforming_count": 0,
                "transport_condition": "Cooler box",
            }
        ],
    }
    created = client.post(
        "/api/transactions",
        json=payload,
        headers={"Authorization": f"Bearer {transaction_supervisor_token}"},
    )
    assert created.status_code == 201

    report = client.get(
        "/api/reports/summary",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert report.status_code == 200
    data = report.json()["data"]
    assert data["summary"]["total"] == 0
    assert data["transactions"] == []

