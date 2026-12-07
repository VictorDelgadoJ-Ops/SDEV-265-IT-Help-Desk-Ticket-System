#!/bin/sh
set -eu

: "${HELPDESK_DB_PASSWORD:?HELPDESK_DB_PASSWORD must be set}"

psql \
    --set=ON_ERROR_STOP=1 \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_DB" \
    --set=app_password="$HELPDESK_DB_PASSWORD" <<'SQL'
CREATE ROLE helpdesk_app LOGIN PASSWORD :'app_password';
ALTER DATABASE it_help_desk OWNER TO helpdesk_app;
SQL

export PGPASSWORD="$HELPDESK_DB_PASSWORD"
psql \
    --set=ON_ERROR_STOP=1 \
    --username helpdesk_app \
    --dbname "$POSTGRES_DB" \
    --file /database/001_initial_schema.sql

psql \
    --set=ON_ERROR_STOP=1 \
    --username helpdesk_app \
    --dbname "$POSTGRES_DB" \
    --file /database/002_ticket_priority.sql
