def _unwrap(body: dict) -> dict:
    return body.get("data", body)


class TestOrganizations:
    def test_create_organization(self, client, admin_token):
        response = client.post(
            "/api/organizations",
            json={
                "name": "مختبر بغداد المركزي",
                "code": "BGD-001",
                "address": "بغداد",
                "phone": "+964-771234567",
                "email": "bgd@lab.iq",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = _unwrap(response.json())
        assert data["name"] == "مختبر بغداد المركزي"
        assert data["code"] == "BGD-001"

    def test_create_organization_duplicate_code(self, client, admin_token):
        client.post(
            "/api/organizations",
            json={"name": "Org1", "code": "ORG-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        response = client.post(
            "/api/organizations",
            json={"name": "Org2", "code": "ORG-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 409

    def test_list_organizations(self, client, admin_token):
        response = client.get(
            "/api/organizations",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200


def test_organization_scope_returns_only_descendants(db):
    from types import SimpleNamespace

    from app.models.organization import Organization
    from app.services.organization_access import organization_scope

    root = Organization(name="Scope Root", code="SCOPE-ROOT", status="active")
    other = Organization(name="Other Root", code="SCOPE-OTHER", status="active")
    db.add_all([root, other])
    db.flush()
    child = Organization(
        name="Scope Child", code="SCOPE-CHILD", status="active",
        parent_organization_id=str(root.id),
    )
    sibling = Organization(
        name="Other Child", code="SCOPE-OTHER-CHILD", status="active",
        parent_organization_id=str(other.id),
    )
    db.add_all([child, sibling])
    db.flush()
    grandchild = Organization(
        name="Scope Grandchild", code="SCOPE-GRANDCHILD", status="active",
        parent_organization_id=str(child.id),
    )
    db.add(grandchild)
    db.flush()

    user = SimpleNamespace(role="supervisor", organization_id=str(root.id))
    assert organization_scope(db, user) == {
        str(root.id), str(child.id), str(grandchild.id)
    }
    assert organization_scope(db, SimpleNamespace(role="admin", organization_id=None)) is None
