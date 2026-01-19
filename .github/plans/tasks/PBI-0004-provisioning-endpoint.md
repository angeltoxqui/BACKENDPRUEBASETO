---
ID: PBI-0004
Title: Endpoint provisioning `/api/super-admin/stores` (create_store_tenant)
Status: Completed
Priority: P0
Owner: TBD
Estimate: 3d
Created: 2026-01-18
Completed: 2026-01-18
Tags: provisioning, supabase, api
---

## Descripción
Implementar el endpoint `POST /api/super-admin/stores` protegido por `get_current_superadmin()` que invoque la RPC `public.create_store_tenant(...)` y opcionalmente use la Supabase Admin API para crear/invitar al owner.

## Acceptance Criteria
- [ ] Endpoint protegido por `get_current_superadmin()` y validación de payload.
- [ ] Llamada a la RPC `public.create_store_tenant(...)` con parámetros validados y manejo de errores.
- [ ] No exponer secretos en la respuesta; logs sanitizados.
- [ ] Tests de integración que ejecuten el RPC en `MASTER_DATABASE_URL` (mock o Docker) y verifiquen creación de entrada en `public.tenants`.

## Definition of Done
- Router en `backend/app/routers/supabase/provisioning.py` implementado y registrado en `main.py`.
- Tests que cubren 401/403/201 behaviors.
- `openmemory.md` referenciado y PR ligado al PBI.

## Notes (session 2026-01-18)
- Endpoint `POST /api/super-admin/stores` implementado con RPC-first approach y fallback ORM para entornos locales.
- Tests de provisioning añadidos; se aplicaron correcciones para pasar (mapper usage y `db_url` NOT NULL). See `backend/tests/superadmin/test_provisioning.py`.

## Steps
1. Añadir router `backend/app/routers/supabase/provisioning.py` con dependencia `get_current_superadmin()`.
2. Implementar llamada a RPC usando `get_master_db()` (ejecutar `SELECT public.create_store_tenant(...)`).
3. (Opcional) Integración con Supabase Admin API para crear/invitar owner usando `SUPABASE_SERVICE_ROLE_KEY` — controlar por flag/feature.
4. Añadir tests de integración y documentar en `docs/`.

## Links
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md` (Flujo “Crear tienda”)
- Memoria relacionada: `openmemory.md` (sección Provisioning)
