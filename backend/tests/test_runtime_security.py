import base64

import pytest

from app.core.config import Settings


DEFAULT_DATABASE_URL = "postgresql+psycopg://lab_user:lab_pass@localhost:5432/lab_txn"
STRONG_SECRET = "test-secret-key-with-at-least-32-bytes"
MFA_KEY = base64.b64encode(b"mfa-production-test-key-32-bytes").decode("ascii")
ARCHIVE_KEY = base64.b64encode(bytes(range(32))).decode("ascii")


def test_production_rejects_default_database_credentials():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        database_url=DEFAULT_DATABASE_URL,
        allowed_origins="https://lab.example",
    )
    with pytest.raises(ValueError, match="DATABASE_URL"):
        settings.validate_runtime_security()


def test_production_rejects_http_or_wildcard_origins():
    for origins in ("http://lab.example", "*"):
        settings = Settings(
            environment="production",
            secret_key=STRONG_SECRET,
            mfa_encryption_key=MFA_KEY,
            database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
            allowed_origins=origins,
        )
        with pytest.raises(ValueError, match="CORS"):
            settings.validate_runtime_security()


def test_production_accepts_explicit_https_origin_and_database():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key=MFA_KEY,
        archive_encryption_key=ARCHIVE_KEY,
        mfa_encryption_key_previous=base64.b64encode(b"mfa-old-key-material-32-bytes!!!").decode("ascii"),
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
        clamav_host="clamav",
        malware_scan_required=True,
        clamav_timeout_seconds=15,
        malware_scan_max_signature_age_hours=72,
    )
    settings.validate_runtime_security()



def test_production_rejects_short_jwt_secret():
    settings = Settings(
        environment="production",
        secret_key="too-short",
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
    )
    with pytest.raises(ValueError, match="32 UTF-8 bytes"):
        settings.validate_runtime_security()


def test_production_rejects_non_hs256_jwt_algorithm():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        algorithm="HS512",
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
    )
    with pytest.raises(ValueError, match="HS256"):
        settings.validate_runtime_security()



def test_production_rejects_missing_mfa_encryption_key():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key="",
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
    )
    with pytest.raises(ValueError, match="MFA_ENCRYPTION_KEY"):
        settings.validate_runtime_security()


def test_production_rejects_missing_redis_rate_limit_store():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key=MFA_KEY,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
    )
    with pytest.raises(ValueError, match="REDIS_URL"):
        settings.validate_runtime_security()


def test_production_rejects_redis_without_password():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key=MFA_KEY,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://valkey:6379/0",
    )
    with pytest.raises(ValueError, match="REDIS_URL"):
        settings.validate_runtime_security()



def test_production_rejects_disabled_malware_scanning():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key=MFA_KEY,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
        clamav_host="clamav",
        malware_scan_required=False,
    )
    with pytest.raises(ValueError, match="MALWARE_SCAN_REQUIRED"):
        settings.validate_runtime_security()


def test_production_rejects_missing_clamav_host():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key=MFA_KEY,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
        malware_scan_required=True,
    )
    with pytest.raises(ValueError, match="CLAMAV_HOST"):
        settings.validate_runtime_security()


def test_development_secret_generation_is_stable_under_concurrency(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    import app.core.config as config

    monkeypatch.setattr(config, "_SECRET_KEY_FILE", tmp_path / "generated-secret.json")
    monkeypatch.setattr(config, "_AUTO_SECRET_KEY", None)
    instances = [config.Settings(environment="test", secret_key="") for _ in range(32)]

    with ThreadPoolExecutor(max_workers=16) as pool:
        keys = list(pool.map(lambda settings: settings.effective_secret_key, instances))

    assert len(set(keys)) == 1
    assert (tmp_path / "generated-secret.json").exists()
    assert (tmp_path / "generated-secret.json").stat().st_mode & 0o777 == 0o600


def test_production_rejects_invalid_previous_mfa_encryption_key():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key=MFA_KEY,
        mfa_encryption_key_previous="not-base64",
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
    )
    with pytest.raises(ValueError, match="MFA_ENCRYPTION_KEY_PREVIOUS"):
        settings.validate_runtime_security()


def test_production_rejects_duplicate_active_and_previous_mfa_keys():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key=MFA_KEY,
        mfa_encryption_key_previous=MFA_KEY,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
    )
    with pytest.raises(ValueError, match="unique"):
        settings.validate_runtime_security()


def test_production_limits_previous_mfa_key_ring_size():
    previous = ",".join(
        base64.b64encode(bytes([index]) * 32).decode("ascii")
        for index in (1, 2, 3)
    )
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        mfa_encryption_key=MFA_KEY,
        mfa_encryption_key_previous=previous,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
    )
    with pytest.raises(ValueError, match="At most two previous"):
        settings.validate_runtime_security()


def _valid_archive_production_settings(**overrides):
    values = {
        "environment": "production",
        "secret_key": STRONG_SECRET,
        "mfa_encryption_key": MFA_KEY,
        "archive_encryption_key": ARCHIVE_KEY,
        "database_url": "postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        "allowed_origins": "https://lab.example",
        "redis_url": "redis://default:strong-pass@valkey:6379/0",
        "clamav_host": "clamav",
        "malware_scan_required": True,
    }
    values.update(overrides)
    return Settings(**values)


def test_production_requires_archive_encryption_key():
    settings = _valid_archive_production_settings(archive_encryption_key="")
    with pytest.raises(ValueError, match="ARCHIVE_ENCRYPTION_KEY"):
        settings.validate_runtime_security()


@pytest.mark.parametrize("key", ["not-base64", base64.b64encode(b"too-short").decode("ascii")])
def test_production_rejects_invalid_archive_encryption_key(key):
    settings = _valid_archive_production_settings(archive_encryption_key=key)
    with pytest.raises(ValueError, match="ARCHIVE_ENCRYPTION_KEY"):
        settings.validate_runtime_security()


def test_production_accepts_exact_32_byte_archive_encryption_key():
    settings = _valid_archive_production_settings()
    settings.validate_runtime_security()
