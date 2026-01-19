---
name: backend-models
description: Guidelines for modifying ORM models, migrations, and schema-agnostic patterns in `backend/app/models`.
---

# Backend Models Skill

When to use:
- Changing or adding SQLAlchemy models, relationships or adding/altering migrations.

Procedure:
1. Inspect existing models and `__table_args__` for schema-agnostic patterns.
2. Propose minimal model changes; prefer adding columns nullable + backfill migration.
3. Create Alembic migration scripts for structural changes; test migration on a fresh tenant schema.
4. Add unit tests for model behavior and integration tests for migrations when needed.
5. Document schema contract and any non-backwards-compatible change in `openmemory.md`.

Examples:
- Adding a nullable column and migration with data-backfill script.

Resources:
- SQLAlchemy 2.0 migration patterns: https://docs.sqlalchemy.org/en/20/
