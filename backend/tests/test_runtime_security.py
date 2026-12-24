import pytest

from app.core.config import Settings


DEFAULT_DATABASE_URL = "postgresql+psycopg://lab_user:lab_pass@localhost:5432/lab_txn"
STRONG_SECRET = "test-secret-key-with-at-least-32-bytes"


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
            database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
            allowed_origins=origins,
        )
        with pytest.raises(ValueError, match="CORS"):
            settings.validate_runtime_security()


def test_production_accepts_explicit_https_origin_and_database():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
        av_scan_required=True,
        clamd_host="10.20.0.15",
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



def test_production_rejects_missing_redis_rate_limit_store():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
    )
    with pytest.raises(ValueError, match="REDIS_URL"):
        settings.validate_runtime_security()


def test_production_rejects_redis_without_password():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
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
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
        av_scan_required=False,
        clamd_host="10.20.0.15",
    )
    with pytest.raises(ValueError, match="AV_SCAN_REQUIRED"):
        settings.validate_runtime_security()


def test_production_rejects_missing_private_clamd_host():
    settings = Settings(
        environment="production",
        secret_key=STRONG_SECRET,
        database_url="postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        allowed_origins="https://lab.example",
        redis_url="redis://default:strong-pass@valkey:6379/0",
        av_scan_required=True,
        clamd_host="",
    )
    with pytest.raises(ValueError, match="CLAMD_HOST"):
        settings.validate_runtime_security()


def test_production_rejects_invalid_clamd_port_and_timeout():
    base = {
        "environment": "production",
        "secret_key": STRONG_SECRET,
        "database_url": "postgresql+psycopg://user:strong-pass@db:5432/lab_txn",
        "allowed_origins": "https://lab.example",
        "redis_url": "redis://default:strong-pass@valkey:6379/0",
        "av_scan_required": True,
        "clamd_host": "10.20.0.15",
    }
    with pytest.raises(ValueError, match="CLAMD_PORT"):
        Settings(**base, clamd_port=70000).validate_runtime_security()
    with pytest.raises(ValueError, match="CLAMD_TIMEOUT_SECONDS"):
        Settings(**base, clamd_timeout_seconds=0).validate_runtime_security()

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
