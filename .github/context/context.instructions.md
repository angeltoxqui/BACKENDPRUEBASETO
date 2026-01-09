Proyecto: SETOI (backend)

Resumen:
- Propósito: Backend para un POS multi-tenant orientado a SaaS.
- Alcance: Este repositorio sirve solo backend (FastAPI). La fuente de identidad es Supabase Auth; la data vive en PostgreSQL (Supabase).

Arquitectura actual (objetivo MVP SaaS):
- Multi-tenencia: schema-per-tenant en una sola DB (`tenant_000001`, `tenant_000002`, ...).
- Resolución de tenant: por `Host` (subdominio) y/o header de desarrollo (`X-Tenant-Id`), con mapeos JSON en `.env`.
- Auth:
	- Owners/Superadmin: JWT de Supabase (validación por JWKS).
	- Employees: login por QR (token UUID) + JWT propio del backend (expiración típica 8h).

Supabase Data API (PostgREST)
- En Opción A (backend-only), `/rest/v1` es **interno**.
- Si ves "API disabled" en el Dashboard, normalmente es porque se revocaron permisos a `anon/authenticated` (hardening esperado).
- Para inspeccionar endpoints de PostgREST/RPC, obtener OpenAPI con `GET <SUPABASE_URL>/rest/v1/` + `Accept: application/openapi+json`.

Estructura relevante del repo:
- `backend/`: app FastAPI.
- `backend/app/core/`: settings + seguridad + middleware.
- `sql/provisioning/`: SQL de bootstrap/provisioning en Supabase (tablas `public.*`, función `public.create_store_tenant(...)`, policies, demos y seeds).

Decisiones de seguridad (Enero 2026):
- Validación de tokens Supabase vía JWKS (`/auth/v1/.well-known/jwks.json`). Evitar enfoques legacy basados en secretos HS256.
- `SUPABASE_SERVICE_ROLE_KEY` solo server-side (nunca en cliente).

---

## Estado actual (8 Ene 2026)

Hecho:
- JWKS de Supabase verificado y accesible.
- Provisioning SQL organizado en `sql/provisioning/` y ejecutado en Supabase (tablas `public.*` + función `public.create_store_tenant(...)`).
- Policies de Supabase Storage corregidas/aplicadas (sin `CREATE POLICY IF NOT EXISTS` y con policies separadas por acción).
- Tenant de ejemplo creado (`tenant_000001`).
- Seed mock disponible para `tenant_000001` en `sql/provisioning/seed_tenant_000001_mock.sql`.

Pendiente inmediato (FASE 1 backend):
- Actualizar `backend/app/core/config.py` con variables Supabase/tenant.
- Implementar `TenantMiddleware` y aplicar `search_path` en `get_db()`.
- Implementar validación JWKS en `backend/app/core/security.py` + dependencias (`get_current_user`, `get_current_superadmin`).

Ver plan vigente: `.github/plans/supabase-endpoints-plan.md`.
