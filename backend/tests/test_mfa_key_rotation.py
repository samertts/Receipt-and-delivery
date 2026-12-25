from types import SimpleNamespace

import pytest

from app.core.config import settings
from scripts import rotate_mfa_encryption_key as rotation


class _Result:
    def __init__(self, records):
        self.records = records

    def scalars(self):
        return self

    def all(self):
        return self.records


class _Session:
    def __init__(self, records):
        self.records = records
        self.commits = 0
        self.rollbacks = 0
        self.closed = False

    def execute(self, _statement):
        return _Result(self.records)

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True


def test_key_rotation_commits_secrets_and_audit_in_one_session(monkeypatch):
    credential = SimpleNamespace(secret_encrypted="old-ciphertext")
    db = _Session([credential])
    monkeypatch.setattr(rotation, "SessionLocal", lambda: db)
    monkeypatch.setattr(settings, "mfa_encryption_key_previous", "old-key")
    monkeypatch.setattr(rotation, "decrypt_totp_secret", lambda value: "BASE32SECRET")
    monkeypatch.setattr(rotation, "encrypt_totp_secret", lambda value: "new-ciphertext")

    audit_calls = []

    def audit(**kwargs):
        audit_calls.append(kwargs)
        assert kwargs["db"] is db
        db.commit()

    monkeypatch.setattr(rotation, "log_audit", audit)

    assert rotation.rotate_mfa_encryption_key(apply=True) == 1
    assert credential.secret_encrypted == "new-ciphertext"
    assert db.commits == 1
    assert db.rollbacks == 0
    assert db.closed is True
    assert len(audit_calls) == 1
    assert audit_calls[0]["action_type"] == "mfa_encryption_key_rotation"


def test_key_rotation_rolls_back_if_audit_persistence_fails(monkeypatch):
    credential = SimpleNamespace(secret_encrypted="old-ciphertext")
    db = _Session([credential])
    monkeypatch.setattr(rotation, "SessionLocal", lambda: db)
    monkeypatch.setattr(settings, "mfa_encryption_key_previous", "old-key")
    monkeypatch.setattr(rotation, "decrypt_totp_secret", lambda value: "BASE32SECRET")
    monkeypatch.setattr(rotation, "encrypt_totp_secret", lambda value: "new-ciphertext")

    def audit(**_kwargs):
        raise RuntimeError("audit persistence failed")

    monkeypatch.setattr(rotation, "log_audit", audit)

    with pytest.raises(RuntimeError, match="audit persistence failed"):
        rotation.rotate_mfa_encryption_key(apply=True)

    assert db.commits == 0
    assert db.rollbacks == 1
    assert db.closed is True


def test_key_rotation_apply_requires_previous_key(monkeypatch):
    monkeypatch.setattr(settings, "mfa_encryption_key_previous", "")
    with pytest.raises(RuntimeError, match="MFA_ENCRYPTION_KEY_PREVIOUS"):
        rotation.rotate_mfa_encryption_key(apply=True)


def test_rotation_cli_reports_runtime_error_without_name_error(monkeypatch, capsys):
    import sys

    monkeypatch.setattr(sys, "argv", ["rotate_mfa_encryption_key.py", "--apply"])

    def fail(*, apply=False):
        raise RuntimeError("controlled rotation failure")

    monkeypatch.setattr(rotation, "rotate_mfa_encryption_key", fail)

    assert rotation.main() == 1
    assert "controlled rotation failure" in capsys.readouterr().err
