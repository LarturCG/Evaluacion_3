#!/bin/sh
set -eu

psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=ON_ERROR_STOP=1 <<'SQL'
\getenv app_password POSTGRES_APP_PASSWORD
\getenv app_user POSTGRES_APP_USER
CREATE ROLE :"app_user" LOGIN PASSWORD :'app_password';
GRANT USAGE, CREATE ON SCHEMA public TO :"app_user";
SQL
