Contexto completo del proyecto SETOI (backend)

Resumen ejecutivo:
- Producto: backend de un POS multi-tenant (SaaS) para restaurantes/tiendas.
- Repositorio: solo backend (FastAPI). Identidad con Supabase Auth. Persistencia en PostgreSQL (Supabase).

Decisiones estratégicas (Enero 2026):
- Multi-tenant: schema-per-tenant en una sola base.
- Tenant ID: 6 dígitos (`tenant_000001`, `tenant_000002`, ...).
- Resolución de tenant: por `Host` y/o header de desarrollo (`X-Tenant-Id`), configurado por JSON en `.env`.
- Auth:
   - Owners/Superadmin: JWT de Supabase, validado por JWKS.
   - Employees: login por QR (UUID) + JWT propio del backend.
- Storage: Supabase Storage con bucket `tenant-qrs` y policies para lectura pública/controlada y escritura restringida.

Estructura del repositorio (lo relevante hoy):
- `backend/`: app FastAPI.
   - `backend/main.py`: entrada de la aplicación.
   - `backend/app/core/config.py`: settings (pendiente de ampliar con variables Supabase/tenant).
   - `backend/app/core/security.py`: seguridad/JWKS (pendiente de implementar).
   - `backend/app/core/middleware/`: middleware (pendiente TenantMiddleware).
- `sql/provisioning/`: SQL para Supabase.
   - `base_setup.sql`: bootstrap de `public.*` + función provisioning `public.create_store_tenant(...)`.
   - `storage_policies.sql`: policies de Storage.
   - `create_demo_tenant.sql`: creación de tenant demo.
   - `seed_tenant_000001_mock.sql`: datos de prueba para el tenant demo.

Seguridad (principios):
- Preferir JWKS para validar tokens de Supabase (evitar enfoques legacy basados en secretos HS256).
- `SUPABASE_SERVICE_ROLE_KEY` se usa solo en backend para Admin API (crear/invitar owner).

Supabase Data API (PostgREST)
- En Opción A, el frontend no consume `/rest/v1`.
- Hardening típico: quitar permisos a `anon/authenticated` en `public`/`tenant_%`.
- Para inspección: OpenAPI con `GET <SUPABASE_URL>/rest/v1/` y `Accept: application/openapi+json` (server-side).

---

## Estado actual (8 Ene 2026)

Completado (Supabase/SQL):
- JWKS verificado (endpoint accesible).
- Bootstrap SQL aplicado en Supabase (tablas `public.tenants`, `public.superadmins`, `public.tenant_users`, etc.).
- `public.create_store_tenant(...)` disponible y funcionando.
- Policies de Storage aplicadas (con sintaxis compatible Postgres: sin `IF NOT EXISTS` y con policies separadas por acción).
- Tenant demo creado (`tenant_000001`).

Disponible en repo:
- SQL de provisioning/demos/seeds en `sql/provisioning/`.

Pendiente (backend):
- Alinear backend a la arquitectura multi-tenant con `search_path` por request.
- Implementar JWKS cacheado + dependencias de auth.
- Implementar endpoints del plan (super-admin provisioning, QR login, etc.) y tests.

Plan de referencia: `.github/plans/supabase-endpoints-plan.md`.
