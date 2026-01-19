---
ID: PBI-0003
Title: Implementar TenantMiddleware y asegurar `search_path`
Status: Completed
Priority: P0
Owner: TBD
Estimate: 3d
Created: 2026-01-18
Completed: 2026-01-18
Tags: tenancy, middleware, db
---

## Descripción
Crear `TenantMiddleware` ASGI que resuelva `tenant_schema` (por `Host` o header `X-Tenant-Id` en dev), valide contra `public.tenants` y setee `request.state.tenant_schema`. Asegurar que `get_db()` aplica `SET search_path` parametrizado y whitelistea `tenant_schema`.

## Acceptance Criteria
- [ ] Middleware registrado en `backend/main.py` y cubierto por tests.
- [ ] `request.state.tenant_schema` se setea correctamente para requests con `Host` conocido o `X-Tenant-Id` en dev.
- [ ] `get_db()` ejecuta `SELECT set_config('search_path', :sp, true)` y commitea la sesión cuando exista `tenant_schema`.
- [ ] Validación/whitelist contra `public.tenants` antes de usar el `tenant_schema`.
- [ ] Tests: unit para resolución de tenant, integration para `search_path` aplicado en session.

## Definition of Done
- Middleware en `backend/app/core/middleware/tenant.py` con tests en `backend/tests/`.
- Cambios en `backend/main.py` y `backend/app/database.py` verificados.
- `openmemory.md` referenciado con este PBI.

## Notes (session 2026-01-18)
- `TenantMiddleware` implementado y registrado en `backend/main.py`.
- `get_db()` aplica `search_path` cuando `request.state.tenant_schema` está presente; tests unit pasaron (`backend/tests/unit/test_search_path.py`).

## Steps
1. Implementar `backend/app/core/middleware/tenant.py` con lógica de resolución por Host & header y lectura de `TENANT_HOST_MAP_JSON` desde settings.
2. Actualizar `backend/app/database.py` para asegurar `search_path` parametrizado y validación de `tenant_schema` contra master DB.
3. Registrar middleware en `backend/main.py` (después de CORS/TrustedHost).
4. Añadir tests unit/integration.

## Links
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md` (sección Tenant routing)
- Memoria relacionada: `openmemory.md` (sección Multi‑tenancy)
