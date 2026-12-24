def test_dashboard_summary_requires_authentication(client):
    response = client.get('/api/dashboard/summary')

    assert response.status_code == 401


def test_dashboard_summary_returns_chart_contract(client, transaction_supervisor_token):
    response = client.get(
        '/api/dashboard/summary',
        params={'days': 7},
        headers={'Authorization': f'Bearer {transaction_supervisor_token}'},
    )

    assert response.status_code == 200
    body = response.json()
    assert body['success'] is True
    assert body['data']['summary']['total_transactions'] == 0
    assert body['data']['summary']['total_organizations'] == 1  # supervisor's assigned test facility
    assert body['data']['summary']['by_status']['draft'] == 0
    assert len(body['data']['trend']) == 7
    assert all({'date', 'count'} <= set(point) for point in body['data']['trend'])
    assert body['data']['recent_transactions'] == []
    assert body['meta']['days'] == 7

def test_system_admin_dashboard_excludes_operational_transaction_data(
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

    response = client.get(
        "/api/dashboard/summary",
        params={"days": 7},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["summary"]["total_transactions"] == 0

