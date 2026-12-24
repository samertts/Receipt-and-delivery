from app.models.organization import Organization


def _unwrap(body: dict) -> dict:
    return body.get("data", body)


class TestUsers:
    def test_create_user(self, client, admin_token, db):
        organization = Organization(
            name="New User Test Facility",
            code="NEW-USER-TEST",
            status="active",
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
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = _unwrap(response.json())
        assert data["username"] == "newuser"
        assert data["role"] == "user"
        from app.models.user import User
        created_user = db.query(User).filter(User.username == "newuser").one()
        assert created_user.must_change_password is True

    def test_create_user_duplicate(self, client, admin_token, db):
        organization = Organization(
            name="Duplicate User Test Facility",
            code="DUP-USER-TEST",
            status="active",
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
            headers={"Authorization": f"Bearer {admin_token}"},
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
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 409

    def test_admin_password_reset_revokes_target_sessions(self, client, admin_token, db):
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
        token = _unwrap(login.json())["access_token"]

        reset = client.put(
            f"/api/users/{target.id}",
            json={"password": "NewTarget@456"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert reset.status_code == 200

        stale = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert stale.status_code == 401

    def test_list_users(self, client, admin_token):
        response = client.get(
            "/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
