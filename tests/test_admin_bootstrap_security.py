"""Security tests for first-run administrator bootstrap."""

import logging
import sqlite3
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def _empty_database():
    from lab_system.app.database.db import SCHEMA

    path = Path(tempfile.mkdtemp(prefix="admin_bootstrap_")) / "bootstrap.db"
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    return path


def _get_conn_for(path):
    @contextmanager
    def get_conn():
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    return get_conn


def _user_count(path):
    conn = sqlite3.connect(str(path))
    try:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()


def test_first_run_fails_closed_without_admin_password(monkeypatch):
    import lab_system.app.services.user_service as user_service
    from lab_system.app.utils.errors import ValidationError

    path = _empty_database()
    monkeypatch.setattr(user_service._db, "get_conn", _get_conn_for(path))
    monkeypatch.delenv("LAB_ADMIN_PASSWORD", raising=False)

    with pytest.raises(ValidationError, match="LAB_ADMIN_PASSWORD must be configured"):
        user_service.seed_default_users()

    assert _user_count(path) == 0


def test_first_run_rejects_weak_admin_password(monkeypatch):
    import lab_system.app.services.user_service as user_service
    from lab_system.app.utils.errors import ValidationError

    path = _empty_database()
    monkeypatch.setattr(user_service._db, "get_conn", _get_conn_for(path))
    monkeypatch.setenv("LAB_ADMIN_PASSWORD", "weak")

    with pytest.raises(ValidationError, match="LAB_ADMIN_PASSWORD is invalid"):
        user_service.seed_default_users()

    assert _user_count(path) == 0


def test_first_run_uses_configured_password_without_logging_it(monkeypatch, caplog):
    import lab_system.app.audit.logger as audit_logger
    import lab_system.app.services.user_service as user_service

    path = _empty_database()
    monkeypatch.setattr(user_service._db, "get_conn", _get_conn_for(path))
    monkeypatch.setattr(audit_logger, "log_action", lambda *args, **kwargs: None)
    password = "StrongAdminPass2026!"
    monkeypatch.setenv("LAB_ADMIN_PASSWORD", password)

    with caplog.at_level(logging.DEBUG):
        assert user_service.seed_default_users() is True

    assert user_service.authenticate("admin", password) is not None
    assert password not in caplog.text
    assert _user_count(path) == 1
