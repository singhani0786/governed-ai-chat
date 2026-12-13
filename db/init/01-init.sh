#!/usr/bin/env bash
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v app_migrator_pw="$APP_MIGRATOR_PASSWORD" \
  -v app_runtime_pw="$APP_RUNTIME_PASSWORD" \
  -v tools_migrator_pw="$TOOLS_MIGRATOR_PASSWORD" \
  -v tools_runtime_pw="$TOOLS_RUNTIME_PASSWORD" <<'EOSQL'
CREATE ROLE app_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'app_migrator_pw';
CREATE ROLE app_runtime  LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'app_runtime_pw';
CREATE ROLE tools_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'tools_migrator_pw';
CREATE ROLE tools_runtime  LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'tools_runtime_pw';

CREATE DATABASE app_db OWNER app_migrator;
CREATE DATABASE tools_db OWNER tools_migrator;

REVOKE ALL ON DATABASE postgres FROM PUBLIC;
REVOKE ALL ON DATABASE app_db FROM PUBLIC;
REVOKE ALL ON DATABASE tools_db FROM PUBLIC;

GRANT CONNECT ON DATABASE app_db TO app_migrator, app_runtime;
GRANT CONNECT ON DATABASE tools_db TO tools_migrator, tools_runtime;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "app_db" <<'EOSQL'
REVOKE ALL ON SCHEMA public FROM PUBLIC;
ALTER SCHEMA public OWNER TO app_migrator;
GRANT USAGE ON SCHEMA public TO app_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE app_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE app_migrator IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO app_runtime;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "tools_db" <<'EOSQL'
REVOKE ALL ON SCHEMA public FROM PUBLIC;
ALTER SCHEMA public OWNER TO tools_migrator;
GRANT USAGE ON SCHEMA public TO tools_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE tools_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO tools_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE tools_migrator IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO tools_runtime;
EOSQL