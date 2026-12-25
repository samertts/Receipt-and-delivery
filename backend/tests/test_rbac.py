from app.models.organization import Organization
from app.models.user import User
from app.services.security import hash_password


class TestRBAC:
    def test_user_cannot_manage_users(self, client, user_token):
        response = client.get(
            "/api/users",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 403

    def test_admin_can_manage_users(self, client, admin_token):
        response = client.get(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

    def test_user_can_view_dashboard_but_not_reports(self, client, user_token):
        headers = {"Authorization": f"Bearer {user_token}"}
        dashboard = client.get("/api/dashboard/summary", headers=headers)
        reports = client.get("/api/reports/summary", headers=headers)
        assert dashboard.status_code == 200
        assert reports.status_code == 403

    def test_admin_profile_returns_permissions(self, client, admin_token):
        response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["role"] == "admin"
        assert "manage_users" in data["permissions"]
        assert "view_reports" in data["permissions"]
        assert set(data["roles"]) == {"admin", "supervisor", "user", "auditor"}

    def test_admin_can_filter_but_cannot_change_operational_user_status(self, client, admin_token, db):
        organization = Organization(
            name="RBAC Test Facility",
            code="RBAC-TEST-01",
            status="active",
        )
        db.add(organization)
        db.flush()
        target = User(
            username="inactive-target",
            full_name="Inactive Target",
            password_hash=hash_password("Target@1234"),
            role="user",
            status="active",
            organization_id=str(organization.id),
        )
        db.add(target)
        db.commit()
        db.refresh(target)
        headers = {"Authorization": f"Bearer {admin_token}"}

        response = client.put(
            f"/api/users/{target.id}",
            json={"status": "inactive"},
            headers=headers,
        )
        assert response.status_code == 403
        db.refresh(target)
        assert target.status == "active"

        profile_after_denial = client.get("/api/v1/auth/me", headers=headers)
        assert profile_after_denial.status_code == 200, profile_after_denial.text

        filtered = client.get("/api/users?status=inactive", headers=headers)
        assert filtered.status_code == 200, filtered.text
        assert all(item["username"] != "inactive-target" for item in filtered.json()["data"])

    def test_admin_cannot_deactivate_themselves(self, client, admin_token, db):
        admin = db.query(User).filter(User.username == "admin").one()
        response = client.put(
            f"/api/users/{admin.id}",
            json={"status": "inactive"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code in (400, 422)

    def test_supervisor_user_admin_is_scoped(self, client, db):
        root = Organization(name="Supervisor Root", code="SUP-ROOT", status="active")
        child = Organization(name="Supervisor Child", code="SUP-CHILD", status="active", parent_organization_id=None)
        outside = Organization(name="Unrelated Facility", code="SUP-OUTSIDE", status="active")
        db.add_all([root, outside])
        db.flush()
        child.parent_organization_id = str(root.id)
        db.add(child)
        db.flush()
        supervisor = User(username="scoped-supervisor", full_name="Scoped Supervisor", password_hash=hash_password("Supervisor@123"), role="supervisor", status="active", organization_id=str(root.id))
        visible = User(username="visible-user", full_name="Visible User", password_hash=hash_password("Visible@123"), role="user", status="active", organization_id=str(child.id))
        hidden = User(username="outside-user", full_name="Outside User", password_hash=hash_password("Outside@123"), role="user", status="active", organization_id=str(outside.id))
        db.add_all([supervisor, visible, hidden])
        db.commit()
        login = client.post("/api/v1/auth/login", json={"username": "scoped-supervisor", "password": "Supervisor@123"})
        assert login.status_code == 200
        body = login.json().get("data", login.json())
        headers = {"Authorization": "Bearer " + body["access_token"]}
        listing = client.get("/api/users", headers=headers)
        assert listing.status_code == 200
        usernames = {item["username"] for item in listing.json()["data"]}
        assert "visible-user" in usernames
        assert "outside-user" not in usernames
        created = client.post("/api/users", json={"username":"new-child-user","full_name":"New Child User","password":"NewChild@123","role":"user","organization_id":str(child.id)}, headers=headers)
        assert created.status_code == 201
        elevated = client.post("/api/users", json={"username":"attempt-admin","full_name":"Attempt Admin","password":"AttemptAdmin@123","role":"admin","organization_id":str(root.id)}, headers=headers)
        assert elevated.status_code == 403
        cross_scope = client.put("/api/users/" + str(hidden.id), json={"status":"inactive"}, headers=headers)
        assert cross_scope.status_code == 403
        promotion = client.put("/api/users/" + str(visible.id), json={"role":"supervisor"}, headers=headers)
        assert promotion.status_code == 403
    def test_user_cannot_delete_transaction(self, client, user_token):
        response = client.delete(
            "/api/transactions/some-id",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 403

    def test_admin_cannot_create_unscoped_non_admin_user(self, client, admin_token):
        response = client.post(
            "/api/users",
            json={
                "username": "unscoped-user",
                "full_name": "Unscoped User",
                "password": "StrongPass@123",
                "role": "user",
                "organization_id": None,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 422
    def test_system_admin_has_no_operational_patient_data_scope(
        self, client, admin_token, db
    ):
        from app.services.organization_access import data_access_scope

        admin = db.query(User).filter(User.username == "admin").one()
        assert data_access_scope(db, admin) == set()

        response = client.get(
            "/api/bls/specimens",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 403
        response = client.get(
            "/api/bls/specimens",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 403

