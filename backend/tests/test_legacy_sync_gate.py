import pytest

from app.api.v1.sync import _ensure_legacy_sync_enabled
from app.core.config import settings
from app.core.exceptions import AppException


@pytest.mark.parametrize("environment", ["production", "prod", "staging", "qa"])
def test_legacy_sync_is_disabled_outside_local_environments(monkeypatch, environment):
    monkeypatch.setattr(settings, "environment", environment)

    with pytest.raises(AppException) as exc_info:
        _ensure_legacy_sync_enabled()

    assert exc_info.value.status_code == 410
    assert exc_info.value.error_code == "LEGACY_SYNC_DISABLED"


@pytest.mark.parametrize("environment", ["development", "dev", "test"])
def test_legacy_sync_remains_available_for_local_development(monkeypatch, environment):
    monkeypatch.setattr(settings, "environment", environment)

    _ensure_legacy_sync_enabled()
