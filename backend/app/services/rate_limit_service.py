"""Shared PostgreSQL/SQLite login rate limiting without storing raw client IPs."""
from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from threading import Lock

from sqlalchemy import case, delete
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.login_rate_limit import LoginRateLimit

_cleanup_lock = Lock()
_cleanup_counter = 0


def check_login_rate_limit(
    db: Session,
    client_ip: str,
    *,
    now: datetime | None = None,
    max_requests: int | None = None,
    window_seconds: int | None = None,
) -> bool:
    """Atomically increment a fixed-window counter shared by all app workers."""
    global _cleanup_counter
    limit = settings.rate_limit_login_max if max_requests is None else max_requests
    window = settings.rate_limit_login_window if window_seconds is None else window_seconds
    if limit < 1 or window < 1:
        raise ValueError("Login rate-limit configuration must be positive")

    current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    current_naive = current.replace(tzinfo=None)
    bucket_epoch = int(current.timestamp()) // window * window
    bucket_start = datetime.fromtimestamp(bucket_epoch, tz=timezone.utc).replace(tzinfo=None)
    secret = settings.effective_secret_key.encode("utf-8")
    key_hash = hmac.new(
        secret,
        f"login:{client_ip or 'unknown'}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        insert = postgresql_insert
    elif dialect == "sqlite":
        insert = sqlite_insert
    else:
        raise RuntimeError(f"Unsupported database for shared login limiting: {dialect}")

    statement = insert(LoginRateLimit).values(
        key_hash=key_hash,
        window_start=bucket_start,
        hits=1,
        updated_at=current_naive,
    )
    statement = statement.on_conflict_do_update(
        index_elements=[LoginRateLimit.key_hash],
        set_={
            "hits": case(
                (LoginRateLimit.window_start == bucket_start, LoginRateLimit.hits + 1),
                else_=1,
            ),
            "window_start": bucket_start,
            "updated_at": current_naive,
        },
    ).returning(LoginRateLimit.hits)

    count = db.execute(statement).scalar_one()
    with _cleanup_lock:
        _cleanup_counter += 1
        should_cleanup = _cleanup_counter >= 100
        if should_cleanup:
            _cleanup_counter = 0
    if should_cleanup:
        db.execute(
            delete(LoginRateLimit).where(
                LoginRateLimit.updated_at < current_naive - timedelta(days=30)
            )
        )
    db.commit()
    return int(count) > limit
