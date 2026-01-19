---
name: database-multi-tenant
description: Describe la arquitectura de base de datos actual (master + tenant DBs) y pautas para evolucionar a multi-tenant schema-per-tenant en Supabase sin romper aislamiento.
---

## Estado actual (hoy)

El repo maneja 2 conceptos:

1) **Master DB**
- Engine: `master_engine`
- Dependency: `get_master_db()`
- Tablas: `superadmins`, `tenants` (metadata)

2) **Tenant DB (legacy)**
- Engine: `engine`
- Dependency: `get_db()`
- Tablas del negocio (usuarios, inventario, mesas, etc.)

3) **Tenant DB dinámico (por db_url)**
- Helper: `get_tenant_db(db_url)` crea Session contra un engine cacheado

Fuentes de verdad:
- `backend/app/database.py`

## Buenas prácticas

- No mezclar operaciones de master con tenant en la misma transacción.
- Validar aislamiento: un tenant nunca debe poder leer datos de otro.
- En tests, preferir overrides de `get_db`/`get_master_db` (ver `backend/tests/conftest.py`).

## Evolución objetivo (plan)

El plan del repo apunta a **schema-per-tenant en PostgreSQL (Supabase)**:

- Resolver tenant por `Host`/subdominio
- Fijar `search_path` a `<tenant_schema>,public` por request
- Evitar URLs por tenant (una sola DB, muchos schemas)

## Checklist si implementas schema-per-tenant

1) Middleware de tenant: resolver `tenant_schema` y guardarlo en `request.state`.
2) `get_db()` debe ejecutar algo como `SELECT set_config('search_path', :sp, true)`.
3) Agregar tests de aislamiento (dos tenants, dos schemas, datos no se cruzan).

## Notas de seguridad

- No hardcodear claves ni tokens.
- Evitar `allow_origins=["*"]` en producción.
