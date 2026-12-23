#!/bin/sh
set -eu

ALEMBIC_CONFIG_PATH="${ALEMBIC_CONFIG:-/app/alembic.ini}"
RUN_MIGRATIONS="${RUN_MIGRATIONS:-false}"

case "${ENVIRONMENT:-development}" in
    production|prod|staging)
        if [ "$RUN_MIGRATIONS" = "true" ]; then
            echo "Production web nodes must not run migrations at startup; use the one-shot migration service." >&2
            exit 1
        fi
        ;;
esac

case "$RUN_MIGRATIONS" in
    true)
        echo "Applying database migrations with Alembic..."
        alembic -c "$ALEMBIC_CONFIG_PATH" upgrade head
        echo "Database migrations applied"
        ;;
    false)
        echo "RUN_MIGRATIONS=false; skipping schema changes on this node"
        ;;
    *)
        echo "RUN_MIGRATIONS must be either true or false" >&2
        exit 1
        ;;
esac

echo "Starting uvicorn..."
exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers "${WEB_CONCURRENCY:-1}" \
    --log-level info \
    --proxy-headers \
    --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-127.0.0.1}"
