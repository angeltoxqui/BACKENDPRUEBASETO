---
name: db-init
description: Guidelines for SQL provisioning scripts and `backend/tests/db_init` SQL used for initializing DBs in containers/tests.
---

# DB Init Skill

When to use:
- Modifying files under `backend/tests/db_init` or `sql/provisioning` that run at DB init.

Procedure:
1. Avoid SQL commands that are version-specific (e.g., `transaction_timeout` in PG17). If necessary, guard with `IF` or `DO` blocks.
2. Prefer idempotent operations (`CREATE SCHEMA IF NOT EXISTS`, `DROP IF EXISTS`), and test restore on a clean volume.
3. Ensure grants reference existing roles or gate them with role existence checks.
4. Update `docs/tests.md` with required Postgres version and any special steps.
5. Run the init scripts in a throwaway container (`docker compose up -d`) and inspect logs for failures.

Examples:
- Conditional grant: `DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='cloudsqlsuperuser') THEN EXECUTE 'GRANT ...'; END IF; END $$;`

Resources:
- Postgres docs: https://www.postgresql.org/docs/
