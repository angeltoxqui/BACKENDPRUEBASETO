---
name: superadmin-tenant-provisioning
description: Guía para trabajar el módulo de superadmin/tenants (CRUD y provisioning) en este repo. Úsalo cuando se agreguen endpoints de creación/gestión de tiendas/tenants.
---

## Estado actual (hoy)

Existe un router de superadmin con prefijo `/api/v1/superadmin` (ver `backend/app/routers/superadmin/__init__.py`).

Incluye:
- `POST /auth/login` (token JWT propio para superadmin)
- CRUD de tenants (en master DB)
- `POST /tenants/{slug}/init-db` (crea tablas del tenant en su DB)

## Dependencias DB

- Master DB: `Depends(get_master_db)`
- Tenant DB: por ahora la creación de tablas se hace creando un engine al vuelo a partir de `tenant.db_url`.

## Buenas prácticas

- Mantener “actor” claro: todas las rutas deben exigir `verify_superadmin` excepto login.
- No usar hashing inseguro en producción: el `hash_password()` actual es solo dev.
- Si agregas provisioning para Supabase:
  - No exponer `service_role`.
  - Preferir flujos de invite/reset.

## Testing mínimo

Agregar/actualizar tests en `backend/tests/test_superadmin.py`:

- Sin auth => 401
- Auth inválida => 401
- Auth válida => 200/201 según el endpoint
- CRUD tenant => crea/lee/actualiza/soft-delete
