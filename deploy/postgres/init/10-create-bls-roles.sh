#!/bin/sh
set -eu

: "${POSTGRES_DB:?POSTGRES_DB is required}"
: "${POSTGRES_USER:?POSTGRES_USER is required}"
: "${POSTGRES_PASSWORD:?POSTGRES_PASSWORD is required}"
: "${BLS_MIGRATOR_PASSWORD:?BLS_MIGRATOR_PASSWORD is required}"
: "${BLS_RUNTIME_PASSWORD:?BLS_RUNTIME_PASSWORD is required}"

require_hex_256() {
    label="$1"
    value="$2"
    case "$value" in
        *[!0123456789abcdefABCDEF]*|'')
            echo "$label must be exactly 64 hexadecimal characters." >&2
            exit 1
            ;;
    esac
    if [ "${#value}" -ne 64 ]; then
        echo "$label must be exactly 64 hexadecimal characters." >&2
        exit 1
    fi
}

require_hex_256 "BLS_MIGRATOR_PASSWORD" "$BLS_MIGRATOR_PASSWORD"
require_hex_256 "BLS_RUNTIME_PASSWORD" "$BLS_RUNTIME_PASSWORD"

if [ "$BLS_MIGRATOR_PASSWORD" = "$BLS_RUNTIME_PASSWORD" ] ||
   [ "$BLS_MIGRATOR_PASSWORD" = "$POSTGRES_PASSWORD" ] ||
   [ "$BLS_RUNTIME_PASSWORD" = "$POSTGRES_PASSWORD" ]; then
    echo "PostgreSQL bootstrap, migrator and runtime passwords must be different." >&2
    exit 1
fi

# This script is executed by the official PostgreSQL image as POSTGRES_USER
# only when PGDATA is initialized for the first time. Do not rerun it against
# an existing production volume without a reviewed role-migration procedure.
psql --set=ON_ERROR_STOP=1 \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_DB" \
    --set=database_name="$POSTGRES_DB" \
    --set=migrator_password="$BLS_MIGRATOR_PASSWORD" \
    --set=runtime_password="$BLS_RUNTIME_PASSWORD" <<'SQL'
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname IN ('bls_migrator', 'bls_runtime')
    ) THEN
        RAISE EXCEPTION
            'BLS database roles already exist; use the reviewed existing-data migration procedure';
    END IF;
END
$$;

CREATE ROLE bls_migrator
    LOGIN PASSWORD :'migrator_password'
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;

CREATE ROLE bls_runtime
    LOGIN PASSWORD :'runtime_password'
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;

ALTER DATABASE :"database_name" OWNER TO bls_migrator;
ALTER SCHEMA public OWNER TO bls_migrator;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE :"database_name" TO bls_migrator, bls_runtime;
GRANT USAGE ON SCHEMA public TO bls_runtime;

ALTER DEFAULT PRIVILEGES FOR ROLE bls_migrator IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO bls_runtime;

ALTER DEFAULT PRIVILEGES FOR ROLE bls_migrator IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO bls_runtime;
SQL
