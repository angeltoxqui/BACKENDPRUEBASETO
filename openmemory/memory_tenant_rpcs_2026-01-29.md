# [Implementation] RPCs and Tenant Provisioning

**Date:** 2026-01-29
**Project:** RootWaveAgency/backend-setoi
**Type:** component, implementation, project_info

## Summary
Se implementaron y validaron las funciones RPC (SECURITY DEFINER) necesarias para el CRUD y lifecycle de `public.tenants`, así como la función de provisioning que crea el schema tenant y aplica la plantilla de tablas.

## What was done
- RPCs creados/actualizados:
  - `create_store_tenant(p_tenant_id BIGINT, p_name text, p_plan text, ...)` → retorna `jsonb` con metadata.
  - `update_store_tenant(p_tenant_id BIGINT, p_name text, p_plan text, p_meta jsonb)` → retorna `jsonb`.
  - `pause_store_tenant(p_tenant_id BIGINT, p_reason text)` → valida estado, marca `suspended`.
  - `resume_store_tenant(p_tenant_id BIGINT)` → valida estado, marca `active`.
- Template y helpers:
  - `apply_tenant_template(p_schema_name text)` → crea las 9 tablas tenant en el schema.
  - Trigger helper `tenants_block_schema_mutation()` ajustado para no verificar la columna `schema_name` (evita P0001).
- Edge Function integration updated:
  - `supabase/functions/tenant_management/index.ts` ahora invoca RPCs arriba y maneja `create`, `update`, `pause`, `resume`.
  - Shared client fixed to use ESM import for Deno runtime.

## Files touched (workspace-relative)
- sql/rcps/create_store_tenant.sql
- sql/rcps/update_store_tenant.sql
- sql/rcps/pause_store_tenant.sql
- sql/rcps/resume_store_tenant.sql
- sql/templates/tenant_schema_template.sql
- sql/helpers/functions.sql (trigger fix)
- supabase/functions/_shared/supabase-client.ts
- supabase/functions/_shared/types.ts
- supabase/functions/tenant_management/index.ts

## Decisions / Rationale
- `tenant_id` uses `BIGINT` consistently across public tables and RPC signatures to avoid overload/ambiguous function resolution in Postgres.
- RPCs return `jsonb` for flexible responses and easier Edge Function handling.
- Deleted/`delete` lifecycle was removed from system per product decision; migrations created to remove delete artifacts.

## Pending
- Implement the same RPC patterns for `public.superadmins` (create/update/delete/upsert) with `BIGINT` where applicable.
- Create RPCs for other public-level tables (`tenant_users`, `schema_migration_history`, etc.) following the same SECURITY DEFINER pattern.
- Ensure all migration files are applied to canonical `supabase/migrations/` and pushed to remote when ready.

## Metadata
- project_id: RootWaveAgency/backend-setoi
- branch: feature-prepare-to-deploy
- author: copilot-assistant (recorded action by agent)

---

(Do not include secrets; this memory is a project-fact record of implemented RPCs and next steps.)
