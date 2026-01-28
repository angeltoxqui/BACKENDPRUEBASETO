y # Plan: Integración y flujo local con Supabase CLI

## Objetivo
Proveer un plan concreto para: desarrollar localmente con `supabase` CLI, aplicar RLS por tenant (schema‑per‑tenant), exponer APIs tenant‑seguras vía Edge Functions/RPC y adaptar el backend y tests al flujo local.

## Resumen de decisiones
- Multi‑tenant: **schema‑per‑tenant** usando `search_path` (ya acordado).
- Exposición pública: usar **Edge Functions** o **RPC** en `public` para operaciones que requieren acceso directo a la base con privilegios.

## Fases y pasos

Fase 0 — Preparación
- Añadir/validar `supabase/config.toml` en el repo (ya presente).
- Añadir `sql/supabase/public.schema.sql` como snapshot de referencia (ya presente).
- Crear `.env.example` con variables: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWKS_URL`, `DATABASE_URL`, `MASTER_DATABASE_URL`, `TENANT_HOST_MAP_JSON`, `TENANT_ORIGINS_JSON`.

Estado actual (parcialmente completado)
- `supabase/config.toml` validado en el repo (presente).
- `sql/public.schema.sql` añadido como snapshot de referencia.
- Se han creado dos migraciones en `supabase/migrations/`:
  - `supabase/migrations/20260128032536_add_tenants_table.sql`
  - `supabase/migrations/20260128032749_public_tenants_policies.sql`

Nota: Estas migraciones y el snapshot `sql/public.schema.sql` ya existen en el repositorio. Ver la sección "Fase 1 — estado" abajo para recomendaciones sobre su uso con el CLI.

Fase 1 — Flujo local con Supabase CLI
- `supabase start` para levantar DB y Edge runtime local.
- Comandos clave:
  - `supabase start`
  - `supabase db reset`
  - `supabase functions serve`
  - `supabase functions deploy <name>`

Fase 1 — estado
- `supabase start` ya fue usado en el flujo local (completado).
- El entorno local está disponible para aplicar migraciones con el CLI.

Recomendación práctica tras ver el estado actual:
- Para aplicar cambios de esquema usando las herramientas nativas del CLI preferimos usar el flujo de migraciones del propio CLI (`supabase migration new` → editar archivo → `supabase migration up` o `supabase db push`).
- Alternativas para el archivo `sql/public.schema.sql`:
  - No es necesario usar `supabase migration new` para cada cambio: puede convertirse en una migración colocando su contenido en un archivo con nombre timestamp dentro de `supabase/migrations/` y luego aplicarlo con `supabase migration up` o `supabase db push`.
  - Si prefieres ejecutar el SQL directamente, puedes aplicarlo con `psql` o con la funcionalidad de consulta del CLI (ej. comandos que permiten ejecutar SQL contra la DB local), pero el flujo recomendado para trazabilidad es usar `supabase/migrations`.

Resumen corto: sí — puedes usar el Supabase CLI para fase 2. El flujo recomendado es crear/editar migraciones en `supabase/migrations/` (o usar `supabase db pull` para generar un snapshot/migration) y luego aplicar con `supabase migration up` o `supabase db push`.

Fase 2 — RLS y migraciones por schema
- Crear plantillas SQL de RLS para tenant (deny-by-default, policies que chequeen `current_setting('search_path')` o verifiquen `tenant_id`).
- Añadir templates en `sql/migrations/templates/tenant_rls/`.
- Crear script `scripts/apply_migrations_per_schema.py` que: lee `public.tenants`, crea/aplica migrations por schema y actualiza `public.schema_migration_history`.

Fase 3 — Edge Functions / RPC
- Implementar Edge Functions para endpoints con necesidad de privilegios (`provisioning`, exportes, operaciones complejas). Validar JWT en Edge Function y aplicar `search_path` internamente o llamar a RPC `SECURITY DEFINER`.
- Probar localmente con `supabase functions serve`.

Fase 4 — Cambios backend (PRs pequeños)
- Registrar `TenantMiddleware` en `backend/main.py` después de CORS/TrustedHost.
- Confirmar que `get_db()` en `backend/app/database.py` aplica `set_config('search_path', :sp, true)` y valida `tenant_schema` contra `public.tenants`.
- Mover a Edge/RPC los endpoints que se benefician de acceso directo a la DB con `service_role`.

Fase 5 — Tests y CI
- Actualizar `backend/tests/conftest.py` para soportar conexión a DB local con `SUPABASE_LOCAL=true`.
- Tests de integración: crear schema temporal, aplicar migrations, validar aislamiento.
- CI: añadir un job que arranque supabase local o use imagen compatible, aplique migrations y ejecute tests.

Fase 6 — Deploy y migración
- `POST /api/super-admin/stores` debe invocar `public.create_store_tenant(...)`, aplicar migrations al nuevo schema y confirmar estado en `public.tenants`.
- Plan de rollback: snapshot DB antes de RLS masivo.

## Comandos de ejemplo (local)
```bash
supabase start
supabase functions serve
python scripts/apply_migrations_per_schema.py --tenants-file sql/tenants_list.json
supabase functions deploy proxy_create_order
```

## Entregables y archivos a añadir/modificar
- `.env.example` (nuevo)
- `sql/migrations/templates/tenant_rls/*.sql` (nuevo)
- `scripts/apply_migrations_per_schema.py` (actualizar/crear)
- `functions/` (Edge Function examples)
- Actualizaciones en: `backend/main.py`, `backend/app/database.py`, `backend/app/core/middleware/tenant.py`, `backend/app/core/security/deps.py`, `backend/tests/conftest.py`.

## Security notes
- Nunca commitear `SUPABASE_SERVICE_ROLE_KEY` ni otros secretos.
- RLS must be deny-by-default; grant minimal privileges via roles or functions.

---
Plan creado y registrado en la documentación del repo.
