from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_CONFIG = ROOT / "backend" / "alembic.ini"


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(ALEMBIC_CONFIG), *args],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def test_alembic_upgrade_is_forward_only_and_preserves_seeded_data(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'alembic.db'}"

    upgraded = _run_alembic(database_url, "upgrade", "head")
    assert upgraded.returncode == 0, upgraded.stderr

    current = _run_alembic(database_url, "current")
    assert current.returncode == 0, current.stderr
    heads = _run_alembic(database_url, "heads")
    assert heads.returncode == 0, heads.stderr
    head_revision = heads.stdout.split()[0]
    assert head_revision in current.stdout

    with sqlite3.connect(tmp_path / "alembic.db") as conn:
        seeded = {
            row[0]: row[1]
            for row in conn.execute(
                "SELECT code, status FROM specimen_form_templates"
            )
        }
        expected_codes = {
            "NBS-001", "NBS-002", "NBS-003",
            "PHC-001", "PHC-002", "PHC-003", "PHC-004",
            "PHC-005", "PHC-006", "PHC-007", "PHC-008",
        }
        assert expected_codes.issubset(set(seeded))
        assert all(seeded[code] == "draft" for code in expected_codes)
        user_columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        assert "must_change_password" in user_columns
        assert "token_version" in user_columns
        assert conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='user_mfa'"
        ).fetchone()
        assert conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='mfa_challenges'"
        ).fetchone()
        assert conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='mfa_recovery_codes'"
        ).fetchone()
        columns = {row[1] for row in conn.execute("PRAGMA table_info(sync_logs)")}
        assert "idempotency_key" in columns
        indexes = {
            row[1]
            for row in conn.execute("PRAGMA index_list(sync_logs)")
        }
        assert "uq_sync_log_idempotency_key" in indexes

    downgraded = _run_alembic(database_url, "downgrade", "-1")
    assert downgraded.returncode != 0
    assert "forward-only" in downgraded.stderr

    current_after_rejected_downgrade = _run_alembic(database_url, "current")
    assert current_after_rejected_downgrade.returncode == 0
    assert head_revision in current_after_rejected_downgrade.stdout

    with sqlite3.connect(tmp_path / "alembic.db") as conn:
        preserved = {
            row[0]: row[1]
            for row in conn.execute(
                "SELECT code, status FROM specimen_form_templates"
            )
        }
        assert expected_codes.issubset(set(preserved))
        assert all(preserved[code] == "draft" for code in expected_codes)

    upgraded_again = _run_alembic(database_url, "upgrade", "head")
    assert upgraded_again.returncode == 0, upgraded_again.stderr

    checked = _run_alembic(database_url, "check")
    assert checked.returncode == 0, checked.stderr
    assert "No new upgrade operations detected" in checked.stdout


def test_production_init_db_is_blocked(monkeypatch):
    from app.core.config import settings
    from app.db.session import init_db

    monkeypatch.setattr(settings, "environment", "production")
    with pytest.raises(RuntimeError, match="alembic upgrade head"):
        init_db()
