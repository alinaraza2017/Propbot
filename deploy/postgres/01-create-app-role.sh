#!/bin/sh
# Creates the restricted application role (D14). Table privileges are granted by the Alembic migration.
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<SQL
CREATE ROLE propbot_app LOGIN PASSWORD '${PROPBOT_APP_DB_PASSWORD}';
GRANT CONNECT ON DATABASE ${POSTGRES_DB} TO propbot_app;
GRANT USAGE ON SCHEMA public TO propbot_app;
SQL
