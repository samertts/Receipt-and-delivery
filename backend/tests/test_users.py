from app.models.organization import Organization


def _unwrap(body: dict) -> dict:
    return body.get("data", body)


class TestUsers:
    def test_create_user(self, client, supervisor_token, db):
        from app.models.user import User
        supervisor = db.query(User).filter(User.username == "bls_supervisor").one()
        organization = Organization(
            name="New User Test Facility",
            code="NEW-USER-TEST",
            status="active",
            parent_organization_id=supervisor.organization_id,
        )
        db.add(organization)
        db.commit()
        response = client.post(
            "/api/users",
            json={
                "username": "newuser",
                "full_name": "New User",
                "password": "NewUser@123",
                "role": "user",
                "organization_id": str(organization.id),
            },
            headers={"Authorization": f"Bearer {supervisor_token}"},
        )
        assert response.status_code == 201
        data = _unwrap(response.json())
        assert data["username"] == "newuser"
        assert data["role"] == "user"
        from app.models.user import User
        created_user = db.query(User).filter(User.username == "newuser").one()
        assert created_user.must_change_password is True

    def test_create_user_duplicate(self, client, supervisor_token, db):
        from app.models.user import User
        supervisor = db.query(User).filter(User.username == "bls_supervisor").one()
        organization = Organization(
            name="Duplicate User Test Facility",
            code="DUP-USER-TEST",
            status="active",
            parent_organization_id=supervisor.organization_id,
        )
        db.add(organization)
        db.commit()
        client.post(
            "/api/users",
            json={
                "username": "dupuser",
                "full_name": "Dup",
                "password": "DupUser@123",
                "role": "user",
                "organization_id": str(organization.id),
            },
            headers={"Authorization": f"Bearer {supervisor_token}"},
        )
        response = client.post(
            "/api/users",
            json={
                "username": "dupuser",
                "full_name": "Dup Again",
                "password": "DupUser@123",
                "role": "user",
                "organization_id": str(organization.id),
            },
            headers={"Authorization": f"Bearer {supervisor_token}"},
        )
        assert response.status_code == 409

    def test_admin_cannot_reset_operational_password_or_take_over_session(
        self, client, admin_token, db
    ):
        from app.models.user import User
        from app.services.security import hash_password

        organization = Organization(
            name="Session Revocation Facility",
            code="SESSION-REVOKE",
            status="active",
        )
        db.add(organization)
        db.flush()
        target = User(
            username="reset-session-target",
            full_name="Reset Session Target",
            password_hash=hash_password("OldTarget@123"),
            role="user",
            status="active",
            organization_id=str(organization.id),
        )
        db.add(target)
        db.commit()
        db.refresh(target)

        login = client.post(
            "/api/v1/auth/login",
            json={"username": "reset-session-target", "password": "OldTarget@123"},
        )
        assert login.status_code == 200
        token = _unwrap(login.json())["access_token"]

        reset = client.put(
            f"/api/users/{target.id}",
            json={"password": "NewTarget@456"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert reset.status_code == 403

        still_valid = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert still_valid.status_code == 200

        old_password_login = client.post(
            "/api/v1/auth/login",
            json={"username": "reset-session-target", "password": "OldTarget@123"},
        )
        assert old_password_login.status_code == 200

    def test_admin_cannot_create_operational_account_with_known_password(
        self, client, admin_token, db
    ):
        organization = Organization(
            name="Admin Provisioning Denial Facility",
            code="ADMIN-PROVISION-DENY",
            status="active",
        )
        db.add(organization)
        db.commit()
        response = client.post(
            "/api/users",
            json={
                "username": "admin-known-password",
                "full_name": "Operational User",
                "password": "KnownByAdmin@123",
                "role": "user",
                "organization_id": str(organization.id),
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 403
        from app.models.user import User
        assert db.query(User).filter(User.username == "admin-known-password").first() is None

    def test_admin_cannot_downgrade_admin_account_into_operational_account(
        self, client, admin_token, db
    ):
        from app.models.user import User
        from app.services.security import hash_password

        organization = Organization(
            name="Admin Downgrade Guard Facility",
            code="ADMIN-DOWNGRADE-GUARD",
            status="active",
        )
        second_admin = User(
            username="second-system-admin",
            full_name="Second System Admin",
            password_hash=hash_password("ExistingAdmin@123"),
            role="admin",
            status="active",
        )
        db.add_all([organization, second_admin])
        db.commit()

        response = client.put(
            f"/api/users/{second_admin.id}",
            json={"role": "user", "organization_id": str(organization.id)},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 403
        db.refresh(second_admin)
        assert second_admin.role == "admin"
        assert second_admin.organization_id is None

        operational = User(
            username="promotion-target",
            full_name="Operational User",
            password_hash=hash_password("ExistingUser@123"),
            role="user",
            status="active",
            organization_id=str(organization.id),
        )
        db.add(operational)
        db.commit()
        promotion = client.put(
            f"/api/users/{operational.id}",
            json={"role": "admin"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert promotion.status_code == 403
        db.refresh(operational)
        assert operational.role == "user"

    def test_admin_cannot_delete_operational_account(
        self, client, admin_token, db
    ):
        from app.models.user import User
        from app.services.security import hash_password

        organization = Organization(
            name="Admin Delete Guard Facility",
            code="ADMIN-DELETE-GUARD",
            status="active",
        )
        target = User(
            username="admin-delete-target",
            full_name="Operational Target",
            password_hash=hash_password("TargetExisting@123"),
            role="user",
            status="active",
            organization_id="",
        )
        db.add(organization)
        db.flush()
        target.organization_id = str(organization.id)
        db.add(target)
        db.commit()

        response = client.delete(
            f"/api/users/{target.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 403
        db.refresh(target)
        assert target.status == "active"

    def test_list_users(self, client, admin_token):
        response = client.get(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
