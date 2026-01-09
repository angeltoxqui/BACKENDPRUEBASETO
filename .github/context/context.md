# CONTEXT — SETOI (Backend) SaaS Multi-Tenant

Propósito del proyecto
- Evolución de MVP local POS a plataforma SaaS multi-tenant con subdominios por cliente.
- Aislamiento de datos por tenant (schema-per-tenant) y autenticación centralizada con Supabase.

Stack actual
- Backend: FastAPI + SQLAlchemy v2 + Pydantic v2
- DB: PostgreSQL en Supabase (schema-per-tenant)
- Auth: Supabase Auth (owners/superadmin) + QR login empleados (JWT propio backend)
- Storage: Supabase Storage (bucket `tenant-qrs`)
- Infra: Docker para dev; despliegue en VM GCloud con SSL

Nota importante (Opción A)
- El frontend **no** debe usar Supabase Data API (`/rest/v1`) directamente.
- El backend valida tokens Supabase por JWKS y ejecuta queries por conexión directa a Postgres.
- Si necesitas inspeccionar endpoints de PostgREST/RPC, usa el OpenAPI (server-side) en `docs/supabase-data-api-public.md`.

Multi-tenant (FASE 1)
- Resolución de tenant por subdominio (Host) usando mapeo en `.env`:
	- TENANT_HOST_MAP_JSON: host → tenant_id
	- TENANT_ORIGINS_JSON: orígenes CORS permitidos por tenant
- Middleware ajusta `search_path` a `<schema>,public` por request.

Datos
- `public`: tenants, superadmins, tenant_users, migration_history
- `tenant_XXXXXX`: employees, inventory, products, tables, orders, cashier

Variables clave (`.env.example`)
- SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_JWKS_URL, JWKS_CACHE_TTL
- TENANT_ORIGINS_JSON, TENANT_HOST_MAP_JSON, BASE_DOMAIN, ALLOWED_HOSTS
- JWT_SECRET, JWT_EXP_HOURS, QR_BUCKET, QR_EXPIRY_DAYS

Fases de implementación
- FASE 1: Settings, TenantMiddleware, CORS dinámico, search_path (en progreso)
- FASE 2: JWT Supabase (JWKS cache) + dependencias
- FASE 3: Provisioning `/api/super-admin/stores`
- FASE 4: QR + login empleados
- FASE 5: Tests integración + documentación
