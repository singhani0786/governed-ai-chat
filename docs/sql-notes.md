# SQL, Database Ownership, and Volume Lifecycle Notes (T08)

## Relational Basics
- **Primary Key (PK):** A unique, non-null identifier for every row in a table (for example, `conversations.id`). Inserting a duplicate PK fails with `duplicate key value violates unique constraint`, protecting the table from duplicate IDs.
- **Foreign Key (FK):** A column in a child table referencing the parent table's primary key (for example, `messages.conversation_id -> conversations.id`). It prevents orphan rows when no matching parent exists.
- **Transactions (`BEGIN` / `COMMIT` / `ROLLBACK`):** Group SQL statements into an all-or-nothing unit. If an error occurs or `ROLLBACK` runs before `COMMIT`, zero partial rows remain in the table.

## Database Ownership & Least Privilege
- One PostgreSQL container (`pgvector/pgvector:pg17`) hosts two isolated databases: `app_db` and `tools_db`.
- **Separate migration and runtime roles (non-superusers, separate passwords in `.env`):**
  - `app_migrator` owns `app_db` and `public` schema (runs DDL/migrations); `app_runtime` has only `CONNECT` + table DML (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) on `app_db`.
  - `tools_migrator` owns `tools_db` and `public` schema (and enables `pgvector` in a later ticket); `tools_runtime` has only `CONNECT` + table DML on `tools_db`.
- Cross-database access is explicitly blocked via `REVOKE ALL ON DATABASE ... FROM PUBLIC` (`app_runtime` cannot connect to `tools_db`, and `tools_runtime` cannot connect to `app_db`).
- **Port `5432` exposure rule:** Port `5432` is never published on the host or VPS (`compose.yaml` has no `ports:` mapping for `postgres`); only containers on the private Compose network can reach it.

## Volume Lifecycle
- Data is stored in the named volume `pgdata` mounted at `/var/lib/postgresql/data`.
- **Restart / recreate container (`docker compose restart postgres` or `down` + `up`):** `pgdata` survives on disk, so inserted rows remain intact.
- **Init scripts (`/docker-entrypoint-initdb.d/01-init.sh`):** Run only when `pgdata` is brand new and empty. On an existing non-empty volume, Postgres skips init scripts so existing data is preserved.
- **Reset to fresh volume:** `docker compose down -v` deletes `pgdata`, allowing `01-init.sh` to re-initialize cleanly on the next `docker compose up`.
