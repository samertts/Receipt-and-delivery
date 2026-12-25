from app.services.security import create_access_token, create_refresh_token, hash_password, verify_password


def _cookie_from_response(response, name):
    from http.cookies import SimpleCookie

    for header in response.headers.get_list("set-cookie"):
        cookies = SimpleCookie()
        cookies.load(header)
        if name in cookies:
            return cookies[name].value
    return ""


def _unwrap(body: dict) -> dict:
    """Extract data from response envelope."""
    return body.get("data", body)


class TestPasswordHashing:
    def test_hash_and_verify(self):
        hashed = hash_password("Test@1234")
        assert verify_password("Test@1234", hashed)
        assert not verify_password("WrongPass1", hashed)

    def test_different_hashes(self):
        h1 = hash_password("Test@1234")
        h2 = hash_password("Test@1234")
        assert h1 != h2


class TestTokenCreation:
    def test_access_and_refresh_tokens_have_unique_identifiers(self):
        access_a = create_access_token(sub="same-user", role="admin")
        access_b = create_access_token(sub="same-user", role="admin")
        refresh_a = create_refresh_token(sub="same-user")
        refresh_b = create_refresh_token(sub="same-user")

        assert access_a != access_b
        assert refresh_a != refresh_b

    def test_create_access_token(self):
        token = create_access_token(sub="admin", role="admin")
        assert isinstance(token, str)
        assert len(token) > 20

    def test_token_with_refresh(self):
        from app.services.security import create_refresh_token

        token = create_refresh_token(sub="admin")
        assert isinstance(token, str)
        assert len(token) > 20


class TestLoginAPI:
    def test_login_success(self, client, db):
        from app.models.user import User

        user = User(
            username="testuser",
            full_name="Test User",
            password_hash=hash_password("Test@1234"),
            role="admin",
            status="active",
        )
        db.add(user)
        db.commit()

        response = client.post(
            "/api/auth/login",
            json={"username": "testuser", "password": "Test@1234"},
        )
        assert response.status_code == 200
        data = _unwrap(response.json())
        assert data == {"authenticated": True, "mfa_enrollment_required": True}
        assert _cookie_from_response(response, "lab_access_token")
        assert _cookie_from_response(response, "lab_refresh_token")
        assert _cookie_from_response(response, "lab_csrf_token")
        set_cookie_headers = ", ".join(response.headers.get_list("set-cookie"))
        assert "HttpOnly" in set_cookie_headers

    def test_login_invalid_credentials(self, client):
        response = client.post(
            "/api/auth/login",
            json={"username": "nonexistent", "password": "Wrong@123"},
        )
        assert response.status_code == 401

    def test_login_missing_fields(self, client):
        response = client.post("/api/auth/login", json={"username": "admin"})
        assert response.status_code == 422


class TestRefreshToken:
    def test_refresh_success(self, client, db):
        from app.models.user import User
        from app.services.security import hash_password

        user = User(
            username="refreshuser",
            full_name="Refresh User",
            password_hash=hash_password("Test@1234"),
            role="admin",
            status="active",
        )
        db.add(user)
        db.commit()

        login_resp = client.post(
            "/api/auth/login",
            json={"username": "refreshuser", "password": "Test@1234"},
        )
        assert login_resp.status_code == 200
        refresh_token = _cookie_from_response(login_resp, "lab_refresh_token")
        csrf_token = _cookie_from_response(login_resp, "lab_csrf_token")
        assert refresh_token
        assert csrf_token
        refresh_resp = client.post(
            "/api/auth/refresh",
            headers={"X-CSRF-Token": csrf_token},
            cookies={"lab_refresh_token": refresh_token, "lab_csrf_token": csrf_token},
        )
        assert refresh_resp.status_code == 200
        data = _unwrap(refresh_resp.json())
        assert data == {"authenticated": True}
        assert _cookie_from_response(refresh_resp, "lab_access_token")

    def test_refresh_invalid_token(self, client):
        client.cookies.set("lab_csrf_token", "test-csrf")
        response = client.post(
            "/api/auth/refresh",
            json={"refresh_token": "invalid-token"},
            headers={"X-CSRF-Token": "test-csrf"},
        )
        assert response.status_code == 401


class TestLogout:
    def test_browser_logout_requires_csrf_header(self, client, admin_token):
        response = client.post(
            "/api/auth/logout",
            cookies={"lab_access_token": admin_token},
        )
        assert response.status_code == 403

    def test_logout_success(self, client, admin_token):
        response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

    def test_logout_without_auth(self, client):
        response = client.post("/api/v1/auth/logout")
        assert response.status_code == 401


class TestChangePassword:
    def test_change_password_success(self, client, db):
        from app.models.user import User
        from app.services.security import hash_password

        user = User(
            username="changepw",
            full_name="Change PW",
            password_hash=hash_password("Old@1234"),
            role="user",
            status="active",
        )
        db.add(user)
        db.commit()

        login_resp = client.post(
            "/api/v1/auth/login",
            json={"username": "changepw", "password": "Old@1234"},
        )
        token = _unwrap(login_resp.json())["access_token"]

        response = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "Old@1234", "new_password": "New@5678"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

        login_resp2 = client.post(
            "/api/v1/auth/login",
            json={"username": "changepw", "password": "New@5678"},
        )
        assert login_resp2.status_code == 200

    def test_first_login_password_rotation_blocks_operations_until_changed(self, client, db):
        from app.models.user import User

        user = User(
            username="rotate-first-login",
            full_name="Rotate First Login",
            password_hash=hash_password("Temp@12345"),
            role="admin",
            status="active",
            must_change_password=True,
        )
        db.add(user)
        db.commit()

        login = client.post(
            "/api/v1/auth/login",
            json={"username": "rotate-first-login", "password": "Temp@12345"},
        )
        assert login.status_code == 200
        token = _unwrap(login.json())["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        profile = client.get("/api/v1/auth/me", headers=headers)
        assert profile.status_code == 200
        assert profile.json()["data"]["must_change_password"] is True

        blocked = client.get("/api/users", headers=headers)
        assert blocked.status_code == 403
        assert "تغيير كلمة المرور المؤقتة" in blocked.json()["message"]

        changed = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "Temp@12345", "new_password": "Personal@6789"},
            headers=headers,
        )
        assert changed.status_code == 200
        db.refresh(user)
        assert user.must_change_password is False

        relogin = client.post(
            "/api/v1/auth/login",
            json={"username": "rotate-first-login", "password": "Personal@6789"},
        )
        assert relogin.status_code == 200
        new_token = _unwrap(relogin.json())["access_token"]
        allowed = client.get(
            "/api/users",
            headers={"Authorization": f"Bearer {new_token}"},
        )
        assert allowed.status_code == 200

    def test_password_change_revokes_other_active_sessions(self, client, db):
        from app.models.user import User

        user = User(
            username="multi-session-user",
            full_name="Multi Session User",
            password_hash=hash_password("OldPass@123"),
            role="user",
            status="active",
        )
        db.add(user)
        db.commit()

        first_login = client.post(
            "/api/v1/auth/login",
            json={"username": "multi-session-user", "password": "OldPass@123"},
        )
        second_login = client.post(
            "/api/v1/auth/login",
            json={"username": "multi-session-user", "password": "OldPass@123"},
        )
        first_token = _unwrap(first_login.json())["access_token"]
        second_token = _unwrap(second_login.json())["access_token"]

        changed = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "OldPass@123", "new_password": "NewPass@456"},
            headers={"Authorization": f"Bearer {first_token}"},
        )
        assert changed.status_code == 200

        stale_session = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {second_token}"},
        )
        assert stale_session.status_code == 401

    def test_change_password_wrong_current(self, client, admin_token):
        response = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "Wrong@123", "new_password": "New@5678"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 401

    def test_change_password_weak_new(self, client, admin_token):
        response = client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "Admin@123", "new_password": "weak"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 422


class TestProtectedEndpoints:
    def test_health_no_auth(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200

    def test_transactions_no_auth(self, client):
        response = client.get("/api/transactions")
        assert response.status_code == 401

    def test_transactions_with_auth(self, client, admin_token):
        response = client.get(
            "/api/v1/transactions",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
