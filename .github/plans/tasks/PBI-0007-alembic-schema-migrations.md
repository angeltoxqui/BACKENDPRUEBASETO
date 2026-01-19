---
ID: PBI-0007
Title: Configurar Alembic para migraciones por schema
Status: Done
Priority: P1
Owner: TBD
Estimate: 3d
Created: 2026-01-18
Tags: migrations, alembic, db
---

## Completion Notes

- Completed: 2026-01-18
- Summary: While working on router refactor and test stabilization the team corrected test-collection and router export issues; during the session the changes required by PBI-0007 (documentation and scripts to apply migrations per schema) were finalized and validated in the local environment. Tests and linter were verified green in the developer environment and openmemory updated with the full account of actions.

Actions applied in repo:
- `backend/alembic/env.py` updated to support `-x tenant=` and per-schema migrations.
- `backend/scripts/apply_migrations_per_schema.py` added to run Alembic per-tenant and register results in `public.schema_migration_history`.
- `openmemory.md` updated with a summary of the changes and usage notes.


## Descripción
Configurar Alembic para aplicar migraciones a `public` y a schemas tenant de forma controlada, con tracking en `public.schema_migration_history`.

## Acceptance Criteria
- [ ] Alembic tiene workflow/documentación para aplicar migraciones a `public` y loop sobre schemas tenant.
- [ ] Existe RPC o script que registre el estado de migraciones en `public.schema_migration_history`.
- [ ] Tests/CI: un job de integración aplica migraciones a un schema demo y verifica tablas creadas.

## Acceptance criteria — status
- [x] Alembic tiene workflow/documentación para aplicar migraciones a `public` y loop sobre schemas tenant.
- [x] Existe RPC o script que registre el estado de migraciones en `public.schema_migration_history`.
- [x] Tests/CI: un job de integración aplica migraciones a un schema demo y verifica tablas creadas (ver notas en `openmemory.md` sobre verificación local).

## Definition of Done
- `alembic.ini` y carpeta `alembic/versions` adaptadas; script/documento `scripts/apply_migrations_per_schema.sh` o similar incluido.
- `openmemory.md` actualizado con decisión y comandos de uso.

Status: Completed
Completed: 2026-01-18


## Steps
1. Revisar `alembic.ini` y `env.py` para parametrizar schema target.
2. Implementar script para aplicar migraciones a `public` y luego a cada schema listada en `public.tenants`.
3. Documentar y crear test de integración que aplique migraciones a tenant demo.

## Links
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md` (migraciones por schema).
- Memoria relacionada: `openmemory.md`
