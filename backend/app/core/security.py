import hashlib
import hmac
import os
import re
import time
from collections import defaultdict
from threading import Lock
from uuid import uuid4
from typing import Optional

from app.core.config import settings
from app.core.logging import logger
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.db.session import SessionLocal
from app.services.rate_limit_service import check_login_rate_limit

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


def validate_password_strength(password: str) -> Optional[str]:
    if len(password) < PASSWORD_MIN_LENGTH:
        return f"كلمة المرور يجب أن تكون على الأقل {PASSWORD_MIN_LENGTH} محارف"
    if len(password) > PASSWORD_MAX_LENGTH:
        return f"كلمة المرور يجب أن تكون أقل من {PASSWORD_MAX_LENGTH} محرف"
    if not re.search(r"[a-z]", password):
        return "كلمة المرور يجب أن تحتوي على حرف صغير على الأقل"
    if not re.search(r"[A-Z]", password):
        return "كلمة المرور يجب أن تحتوي على حرف كبير على الأقل"
    if not re.search(r"\d", password):
        return "كلمة المرور يجب أن تحتوي على رقم على الأقل"
    if not re.search(r"[@$!%*#?&_]", password):
        return "كلمة المرور يجب أن تحتوي على رمز خاص على الأقل (@$!%*#?&_)"
    return None


class MemoryRateLimiter:
    """Per-process fallback limiter; not a distributed security boundary."""


    def __init__(self, max_requests: int = 10, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: dict[str, list[float]] = defaultdict(list)
        self._cleanup_counter = 0
        self._lock = Lock()

    def is_rate_limited(self, key: str) -> bool:
        with self._lock:
            now = time.time()
            self.requests[key] = [
                t for t in self.requests[key] if now - t < self.window_seconds
            ]

            # Periodic cleanup every 1000 requests
            self._cleanup_counter += 1
            if self._cleanup_counter >= 1000:
                self._cleanup_counter = 0
                cutoff = now - self.window_seconds
                self.requests = defaultdict(
                    list,
                    {k: v for k, v in self.requests.items() if v and v[-1] > cutoff},
                )

            if len(self.requests[key]) >= self.max_requests:
                return True
            self.requests[key].append(now)
            return False


class RateLimitBackendUnavailable(RuntimeError):
    """Raised when the shared rate-limit store cannot enforce a limit."""


class RedisRateLimiter:
    """Atomic sliding-window limiter backed by a Redis-protocol-compatible store."""

    _SCRIPT = """
    local redis_time = redis.call('TIME')
    local now_ms = (tonumber(redis_time[1]) * 1000)
        + math.floor(tonumber(redis_time[2]) / 1000)
    local window_ms = tonumber(ARGV[1])
    local max_requests = tonumber(ARGV[2])
    local cutoff = now_ms - window_ms

    redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', cutoff)
    local current_count = redis.call('ZCARD', KEYS[1])

    if current_count >= max_requests then
        redis.call('PEXPIRE', KEYS[1], window_ms)
        return 1
    end

    redis.call('ZADD', KEYS[1], now_ms, ARGV[3])
    redis.call('PEXPIRE', KEYS[1], window_ms)
    return 0
    """

    def __init__(
        self,
        max_requests: int = 10,
        window_seconds: int = 60,
        redis_client=None,
    ) -> None:
        if max_requests < 1 or window_seconds < 1:
            raise ValueError("Rate-limit count and window must be positive")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._key_secret = settings.effective_secret_key

        if redis_client is not None:
            self._redis = redis_client
            return

        if not settings.redis_url:
            raise RuntimeError("REDIS_URL is required for a shared API rate limiter")

        try:
            import redis
        except ImportError as exc:
            raise RuntimeError("redis Python client is required for production") from exc

        self._redis = redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
            health_check_interval=30,
        )

    def ping(self) -> None:
        try:
            if not self._redis.ping():
                raise RuntimeError("Shared rate-limit store returned an unsuccessful PING")
        except Exception as exc:
            raise RateLimitBackendUnavailable(
                "Shared API rate-limit storage is unavailable"
            ) from exc

    def is_rate_limited(self, key: str) -> bool:
        key_digest = hmac.new(
            self._key_secret.encode("utf-8"),
            key.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        redis_key = f"bls:api-rate-limit:{key_digest}"
        window_ms = self.window_seconds * 1000
        member = uuid4().hex

        try:
            result = self._redis.eval(
                self._SCRIPT,
                1,
                redis_key,
                window_ms,
                self.max_requests,
                member,
            )
        except Exception as exc:
            raise RateLimitBackendUnavailable(
                "Shared API rate-limit storage is unavailable"
            ) from exc
        return bool(result)


fallback_limiter = MemoryRateLimiter(
    max_requests=settings.rate_limit_api_max,
    window_seconds=settings.rate_limit_api_window,
)

if settings.environment.lower() in {"prod", "production", "staging"}:
    # Production configuration validation requires an authenticated shared store.
    # No per-process fallback is allowed for production traffic.
    api_rate_limiter = RedisRateLimiter(
        max_requests=settings.rate_limit_api_max,
        window_seconds=settings.rate_limit_api_window,
    )
elif settings.redis_url:
    try:
        api_rate_limiter = RedisRateLimiter(
            max_requests=settings.rate_limit_api_max,
            window_seconds=settings.rate_limit_api_window,
        )
        logger.info("Using shared Redis-protocol rate limiter")
    except Exception as exc:
        logger.warning("Shared rate limiter unavailable in development: %s", exc)
        api_rate_limiter = fallback_limiter
else:
    api_rate_limiter = fallback_limiter


def _check_database_login_limit(client_ip: str) -> bool:
    db = SessionLocal()
    try:
        return check_login_rate_limit(db, client_ip)
    finally:
        db.close()


async def rate_limit_middleware(request: Request, call_next):
    if os.environ.get("TESTING") and not os.environ.get("RATE_LIMIT_FORCE_ENABLED"):
        return await call_next(request)

    if os.environ.get("RATE_LIMIT_DISABLED"):
        if settings.environment.lower() in {"prod", "production", "staging"}:
            return JSONResponse(
                status_code=503,
                content={
                    "detail": "Rate limiting cannot be disabled in this environment",
                    "error_code": "RATE_LIMIT_REQUIRED",
                },
            )
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"

    if "/auth/login" in request.url.path:
        try:
            db_limited = await run_in_threadpool(_check_database_login_limit, client_ip)
        except Exception:
            logger.exception("Shared login rate-limit storage is unavailable")
            return JSONResponse(
                status_code=503,
                content={
                    "detail": "خدمة تسجيل الدخول غير متاحة مؤقتاً؛ تعذر التحقق من حدود المحاولات",
                    "error_code": "RATE_LIMIT_BACKEND_UNAVAILABLE",
                },
            )
        if db_limited:
            logger.warning(
                "Login rate limit exceeded",
                extra={"path": request.url.path},
            )
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "طلبات كثيرة - الرجاء المحاولة لاحقاً",
                    "error_code": "RATE_LIMIT",
                },
            )
    else:
        try:
            api_limited = await run_in_threadpool(
                api_rate_limiter.is_rate_limited, client_ip
            )
        except RateLimitBackendUnavailable:
            logger.exception("Shared API rate-limit storage is unavailable")
            if settings.environment.lower() in {"prod", "production", "staging"}:
                return JSONResponse(
                    status_code=503,
                    content={
                        "detail": "خدمة الطلبات غير متاحة مؤقتاً؛ تعذر التحقق من حدود الاستخدام",
                        "error_code": "RATE_LIMIT_BACKEND_UNAVAILABLE",
                    },
                )
            api_limited = fallback_limiter.is_rate_limited(client_ip)

        if api_limited:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "طلبات كثيرة - الرجاء المحاولة لاحقاً",
                    "error_code": "RATE_LIMIT",
                },
            )

    response = await call_next(request)
    return response
