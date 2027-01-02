from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.login_rate_limit import LoginRateLimit
from app.services.rate_limit_service import check_login_rate_limit


def test_login_rate_limit_is_shared_and_uses_hashed_ip(db):
    client_ip = "192.0.2.44"
    start = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
    for _ in range(5):
        assert not check_login_rate_limit(
            db, client_ip, now=start, max_requests=5, window_seconds=60
        )
    assert check_login_rate_limit(
        db, client_ip, now=start, max_requests=5, window_seconds=60
    )
    row = db.query(LoginRateLimit).one()
    assert row.key_hash != client_ip
    assert len(row.key_hash) == 64
    assert row.hits == 6


def test_login_rate_limit_resets_on_next_window(db):
    client_ip = "192.0.2.45"
    start = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
    for _ in range(6):
        check_login_rate_limit(
            db, client_ip, now=start, max_requests=5, window_seconds=60
        )
    next_window = start + timedelta(seconds=60)
    assert not check_login_rate_limit(
        db, client_ip, now=next_window, max_requests=5, window_seconds=60
    )
    row = db.query(LoginRateLimit).one()
    assert row.hits == 1
