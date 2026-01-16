# CONTEXT — SETOI (Backend) SaaS Multi‑Tenant

## Propósito del proyecto
- Evolución de MVP local POS a plataforma SaaS multi‑tenant con subdominios por cliente.
- Aislamiento de datos por tenant (schema‑per‑tenant) y autenticación centralizada con Supabase.

## Stack actual
- Backend: FastAPI + SQLAlchemy 2.x + Pydantic v2 (`pydantic-settings`).
- DB: PostgreSQL en Supabase (schema‑per‑tenant).
- Auth: Supabase Auth (owners/superadmin) + QR login empleados (JWT propio backend).
- Storage: Supabase Storage (bucket `tenant-qrs`).

## Nota importante (Opción A)
- El frontend **no** debe usar Supabase Data API (`/rest/v1`) directamente.
- El backend valida tokens Supabase por JWKS (RS256) y ejecuta queries por conexión directa a Postgres.
- Para inspeccionar endpoints de PostgREST/RPC, usar el OpenAPI server‑side en `docs/supabase-data-api-public.md`.

## Multi‑tenant (FASE 1)
- Resolución de tenant por Host/subdominio usando mapeo en `.env`:
  - `TENANT_HOST_MAP_JSON`: host → `tenant_schema`
  - `TENANT_ORIGINS_JSON`: orígenes CORS permitidos por tenant
- El backend ajusta `search_path` a `<tenant_schema>,public` por request cuando se resuelve el tenant.

## Datos
- `public`: tenants, superadmins, tenant_users, schema_migration_history.
- `tenant_XXXXXX`: employees, inventory, products, tables, orders, cashier.

## Variables clave
- Supabase: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWKS_URL`, `JWKS_CACHE_TTL`.
- Tenant routing: `TENANT_ORIGINS_JSON`, `TENANT_HOST_MAP_JSON`, `BASE_DOMAIN`, `ALLOWED_HOSTS`.
- JWT/QR: `JWT_SECRET`, `JWT_EXP_HOURS`, `QR_BUCKET`, `QR_EXPIRY_DAYS`.
- DB: `DATABASE_URL`, `MASTER_DATABASE_URL`.

## Estado actual (13 Ene 2026)
- Seguridad: `decode_supabase_token()` valida tokens Supabase con `RS256` usando JWKS.
- DB:
  - `DATABASE_URL` y `MASTER_DATABASE_URL` ya son parte de Settings (Pydantic no las ignora).
  - `get_db()` vuelve a ser una dependencia generator válida y aplica `search_path` si existe `request.state.tenant_schema`.
  - Lifespan no crashea si no hay master DB configurada.
- Tests:
  - El hook `pytest_ignore_collect` usa la nueva firma `collection_path` (evita warnings que frenan pytest).
  - El test de conexión DB se salta automáticamente cuando el DSN no es Postgres (p.ej. SQLite en tests).

Pendiente inmediato:
- Implementar `TenantMiddleware` (resolver tenant por Host/header) y CORS/TrustedHost dinámicos según JSON de settings.
- Endpoints superadmin (provisioning `/api/super-admin/stores`) y hardening multi‑tenant (whitelist en `public.tenants`).

## Diagnóstico — `db-check`

Existe un chequeo (`manage.py db-check`) para validar conectividad con `DATABASE_URL` y `MASTER_DATABASE_URL`.

Errores comunes:
- "invalid percent-encoded token": el DSN contiene caracteres especiales no percent‑encoded.
  - Solución: percent‑encode del password (p.ej. `urllib.parse.quote_plus`).
- "failed to resolve host ... getaddrinfo failed": host Supabase placeholder o problema DNS/red.

Notas operativas:
- `db-check` intenta usar `psycopg` (psycopg3) y, si no está disponible, `psycopg2`.
- El chequeo redacta la contraseña en los logs (muestra `***`).
    Alternativas: usar formato libpq (clave=valor) o variables de entorno separadas para las
