---
ID: PBI-0007
Title: Configurar Alembic para migraciones por schema
Status: Proposed
Priority: P1
Owner: TBD
Estimate: 3d
Created: 2026-01-18
Tags: migrations, alembic, db
---

## Descripción
Configurar Alembic para aplicar migraciones a `public` y a schemas tenant de forma controlada, con tracking en `public.schema_migration_history`.

## Acceptance Criteria
- [ ] Alembic tiene workflow/documentación para aplicar migraciones a `public` y loop sobre schemas tenant.
- [ ] Existe RPC o script que registre el estado de migraciones en `public.schema_migration_history`.
- [ ] Tests/CI: un job de integración aplica migraciones a un schema demo y verifica tablas creadas.

## Definition of Done
- `alembic.ini` y carpeta `alembic/versions` adaptadas; script/documento `scripts/apply_migrations_per_schema.sh` o similar incluido.
- `openmemory.md` actualizado con decisión y comandos de uso.

## Steps
1. Revisar `alembic.ini` y `env.py` para parametrizar schema target.
2. Implementar script para aplicar migraciones a `public` y luego a cada schema listada en `public.tenants`.
3. Documentar y crear test de integración que aplique migraciones a tenant demo.

## Links
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md` (migraciones por schema).
- Memoria relacionada: `openmemory.md`
