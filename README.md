## SETOI (backend)

Backend FastAPI para un POS SaaS multi-tenant.

**Stack**
- FastAPI + SQLAlchemy v2 + Pydantic v2
- PostgreSQL en Supabase (schema-per-tenant: `tenant_000001`, `tenant_000002`, ...)
- Auth: Supabase Auth (owners/superadmin) + login empleados (QR / token) con JWT propio del backend
- Storage: Supabase Storage (bucket `tenant-qrs`)

**Documentación**
- Contexto general: docs/CONTEXT.md
- Quick start: docs/QUICK_START.md
- Contrato de endpoints (FastAPI): docs/endpoints_frontend.md
- Endpoints de superadmin (FastAPI): docs/endpoints_super_admin.md
- Supabase Data API (PostgREST/RPC): docs/supabase-data-api-public.md

**Plan vigente**
- .github/plans/supabase-endpoints-plan.md
