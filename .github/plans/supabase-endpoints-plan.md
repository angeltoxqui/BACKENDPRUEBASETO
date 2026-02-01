# [DEPRECATED] - Plan: Endpoints Backend con Supabase

> ⚠️ **ESTE PLAN HA SIDO CONSOLIDADO**  
> Ver el nuevo plan unificado: **[general-plan.instructions.md](general-plan.instructions.md)**

## Redirección

Este documento histórico ha sido reemplazado por el enfoque unificado que incluye:

- **Tenant Token System** (3 meses cache)
- **Edge Functions Migration** (eliminación de direct DB access)  
- **Test Utilities Reusables** 
- **DNS-based Tenant Routing** optimizado

## Nueva Estructura

### Plan Principal
📘 **[general-plan.instructions.md](general-plan.instructions.md)** - Plan maestro

### PBIs Activos  
- **[PBI-001](tasks/PBI-001-tenant-token-system.md)** - Tenant Token System
- **[PBI-002](tasks/PBI-002-cookie-management-integration.md)** - Cookie Management  
- **[PBI-003](tasks/PBI-003-migrate-protected-routers.md)** - Migrate Protected Routers
- **[PBI-004](tasks/PBI-004-migrate-private-routers.md)** - Migrate Private Routers
- **[PBI-005](tasks/PBI-005-business-operations-edge-function.md)** - Business Operations Edge Function
- **[PBI-006](tasks/PBI-006-integration-tests-edge-functions.md)** - Integration Tests
- **[PBI-007](tasks/PBI-007-dns-tenant-routing-enhancement.md)** - DNS Enhancement
- **[PBI-008](tasks/PBI-008-security-headers-rate-limiting.md)** - Security & Rate Limiting

---

## Información Histórica

Las decisiones técnicas de este documento han sido incorporadas en el nuevo plan:

✅ **Conservado**: Multi-tenant schema-per-tenant, Supabase Auth JWKS, tenant routing  
🔄 **Evolucionado**: Direct DB access → Edge Functions, tenant resolution → token caching  
📈 **Mejorado**: Test utilities, code reusability, performance optimization

Para implementación actual, seguir el **[plan maestro unificado](general-plan.instructions.md)**.
## 1) Decisiones ya confirmadas
- Multi‑tenant: **schema‑per‑tenant** (una sola base, muchos schemas identificados `tenant_000001`, ...).
- `tenant_id`/`schema_name`: formato `tenant_000001` (string). Se validará y whitelistará desde `public.tenants`.
- Nombres de tablas: estándar dentro del schema (sin sufijos por tenant).
- Auth: **Supabase Auth** (JWT RS256, validar con JWKS).
- Auditoría: campos `created_at/updated_at/created_by/updated_by` en tablas clave.
- Migraciones: migraciones versionadas por schema (Alembic + tracking en `public.schema_migration_history`).
- Provisioning: RPC `public.create_store_tenant(...)` para crear schema y datos iniciales.
## 3) Tenant routing (subdominios / claims)
**Objetivo**: resolver `tenant_schema` y fijar `search_path` antes de ejecutar queries en cada request.

1) Resolver tenant
- Middleware ASGI `TenantMiddleware`:
  - Lee `Host` (p.ej. `tenant-000001.example.com`) y/o el claim `tenant_id` validado del JWT.
  - Si se resuelve por Host, mapear con `TENANT_HOST_MAP_JSON` o consultar `public.tenants`.
  - Guardar en `request.state.tenant_schema` (ej. `tenant_000001`).
2) En cada request (en `get_db()` dependency)
- Abrir una `Session()` (SQLAlchemy 2.x).
- Verificar `request.state.tenant_schema` y ejecutar parametrizado:
  ```py
  session.execute(text("SELECT set_config('search_path', :sp, true)"), {"sp": f"{tenant_schema},public"})
  session.commit()
3) Bloqueo por suspensión
- `TenantMiddleware` o `get_db()` debe comprobar `public.tenants.status` y devolver `403` si `suspended`.
### 3.1 CORS y routing simples vía JSON en `.env`
Para simplificar el despliegue inicial, ofrecemos variables JSON en `.env`:
- `TENANT_ORIGINS_JSON`: mapa `tenant_schema -> [allowed origins]` (se unen para configurar CORS en `main.py`).
- `TENANT_HOST_MAP_JSON`: mapa `host -> tenant_schema` para resolver tenant por `Host`.
## 4) Auth (Supabase) y roles
### 4.1 Verificación JWT (recomendación práctica)
- Implementar `JWKSManager` con TTL para cachear `SUPABASE_JWKS_URL`.
- `get_current_user()` valida token y retorna claims.
- `get_current_superadmin()` consulta `public.superadmins` usando `get_master_db()`.
### 4.2 Resolución de tenant desde claims
- Si el JWT incluye `tenant_id` claim, usarlo (verificar en `public.tenants`).
- Si no, resolver usando `public.tenant_users` (mapping entre `auth.users.id` y tenant) basado en `sub` claim.
## 6) Endpoints a implementar (mapeo por módulos)
## 6) Flujo “Crear tienda” (provisioning)
1) Superadmin llama `POST /api/super-admin/stores` (protegido por `get_current_superadmin`).
2) Backend (opcional) crea/invita owner en Supabase Auth usando `SUPABASE_SERVICE_ROLE_KEY`.
3) Backend invoca RPC `select public.create_store_tenant(...)` o `/rpc/create_store_tenant` para:
  - crear schema (clonando tenant template),
  - ejecutar DDL inicial y seed,
  - insertar metadata en `public.tenants`.
4) Responder con `tenant_schema` y metadata (sin secretos).
## 10) Orden recomendado de implementación (detalle técnico)
1) DB: confirmar bootstrap SQL y `public.create_store_tenant(...)` (ya completado para demo).
2) Seguridad centralizada (JWKS) y dependencias FastAPI:
  - `JWKSManager`, `get_current_user()`, `get_current_superadmin()`.
3) Tenant middleware + `get_db()` con `search_path`:
  - `TenantMiddleware` que pone `request.state.tenant_schema`.
  - `get_db()` que abre `Session()` y aplica `SET search_path` de forma parametrizada.
4) Refactor routers para usar dependencias centralizadas (no validar token manualmente dentro de routers).
5) Endpoint `/api/super-admin/stores` (provisioning) — usar RPC y opcionalmente Admin API.
6) Implementar endpoints core (inventory/products/orders/tables/cashier) y pruebas de integración.
7) Hardening: Alembic por schema, CI/CD y secrets management.
# Plan — Endpoints Backend con Supabase (Auth + Multi‑tenant)

Este plan define cómo implementar los endpoints del contract “Rootventory” usando **FastAPI** como único backend, **Supabase Auth** para identidad, y **PostgreSQL en Supabase Cloud** con **schema‑per‑tenant** (`tenant_000001`, `tenant_000002`, …).

## 0) Alcance
- Este proyecto se llama "SETOI", actualmente la documentacion se encuentra desactualizada, por ende, hay que actualizarala y adaptarla a las necesidades actuales del proyecto.
- Este repositorio **solo sirve backend**.
- Se implementan endpoints para: **Super Admin**, **Auth/Users**, **Inventory**, **Products/Recipes**, **Tables**, **Orders**, **Cashier**, **Reports**.
- Multi‑tenencia por subdominio/Host y búsqueda en `public.tenants`.

## 1) Decisiones ya confirmadas
- Multi‑tenant: **schema‑per‑tenant** (una DB, muchos schemas).
- `tenant_id`: numérico con **6 dígitos** (`tenant_000001`).
- Nombres de tablas: **estándar** dentro del schema (no sufijos por tenant).
- Auth: usar **Supabase Auth** (JWT) para identidad y seguridad.
- Auditoría: **simple** (campos `created_at/updated_at/created_by/updated_by` en tablas clave).
- Migraciones: **Opción A** (migraciones versionadas + tracking por schema).
- Superadmin puede crear tiendas y asignar administradores/owners.

## 2) Modelo de datos (resumen mínimo)
### 2.1 Schema `public` (global)
- `public.tenants`: metadata de tienda (plan/status/nextPayment/revenue) y `schema_name` derivado.
- `public.superadmins`: lista de `auth.users.id` con privilegio global.
- `public.tenant_users`: mapping `tenant_id + auth_user_id + role` (owner/admin) a nivel plataforma.
- `public.schema_migration_history`: tracking de migraciones por schema.

### 2.2 Schema tenant (`tenant_000001`, …)
- `employees`: usuarios internos de tienda (vinculados a `auth.users.id`) con role (`admin|mesero|cocinero|cajero`) y `in_shift`.
- `insumos`, `recetas`, `receta_insumo`, `productos`.
- `mesas` (polling cada ~3s).
- `ordenes` + `orden_items`.
- `cashier_sessions`, `payments`, `expenses`.

## 3) Tenant routing (subdominios)
**Objetivo**: resolver `tenant_id` y fijar `search_path` antes de ejecutar queries.

1) Resolver tenant
- Middleware lee `Host` (p.ej. `tenant-1.tudominio.com`) o header en dev (`X-Tenant-Id`).
- Busca en `public.tenants` el `schema_name`.

2) En cada request
- Abrir sesión SQLAlchemy.
- Ejecutar `select set_config('search_path', '<schema>,public', true)`.

3) Bloqueo por suspensión
- Si `public.tenants.status = 'suspended'`, rechazar requests con `403`.

### 3.1 CORS y routing simples vía JSON en `.env`
- Para simplificar, se usarán dos claves JSON en `.env`:
  - `TENANT_ORIGINS_JSON`: mapa `tenant_id -> [orígenes permitidos]` (se unen para configurar CORS).
  - `TENANT_HOST_MAP_JSON`: mapa `host -> tenant_id` para resolver el tenant por `Host`.
- Ejemplos:
  - `TENANT_ORIGINS_JSON={"tenant_000001":["https://tenant-000001.example.com"],"dev":["http://localhost:3000"]}`
  - `TENANT_HOST_MAP_JSON={"tenant-000001.example.com":"tenant_000001"}`
- Con esto:
  - CORS se configura con la unión de todos los orígenes del JSON.
  - El middleware de tenant resuelve `tenant_id` leyendo `Host` y consultando el mapa; en dev, fallback a `X-Tenant-Id`.

## 4) Auth (Supabase) y roles
### 4.1 Verificación JWT
- Backend valida JWT de Supabase (JWKS) en cada request.
- Extraer `user_id` (`sub`) y usarlo para:
  - validar superadmin (`public.superadmins`), o
  - validar pertenencia tenant (`public.tenant_users` / `tenant_x.employees`).

### 4.2 Login contract `POST /api/auth/login` (username + pin)
El contract actual usa `{ username, pin }`. Hay dos opciones:

**Opción A (recomendada para MVP sin romper UX actual)**
- `employees` guarda `username` + `pin_hash` (argon2/bcrypt) dentro del schema del tenant.
- El backend valida `pin` y emite un JWT propio (o cookie) para el frontend.
- Supabase Auth se usa al 100% para superadmins y owners; empleados usan pin local.

**Opción B (100% Supabase Auth para todos)**
- Cada empleado es también un usuario Supabase Auth.
- Se genera un email interno (p.ej. `<tenant_id>_<username>@internal.local`) y password = pin.
- Pros: un solo sistema de tokens.
- Contras: pin suele ser débil; requiere políticas adicionales (reset, longitud mínima, rate limit).

Decisión pendiente: elegir A o B antes de implementar `/api/auth/login`.

## 5) Endpoints a implementar (mapeo por módulos)
### 5.1 Super Admin — prefijo `/api/super-admin`
- `GET /stores` → lista desde `public.tenants` + `meta.adminName`/`adminEmail`.
- `POST /stores` → flujo:
  1) validar superadmin
  2) crear usuario owner/admin en Supabase Auth (Admin API con `service_role`)
  3) ejecutar SQL provisioning (`public.create_store_tenant(...)`)
  4) responder con store creado
- `PATCH /stores/{id}/status` → actualiza `public.tenants.status`.

### 5.2 Auth/Users — prefijos `/api/auth` y `/api/users`
- `POST /auth/login` → ver sección 4.2.
- `GET /users` → listar empleados del tenant actual.
- `PUT /users/{id}` → editar empleado (nombre/rol/pin si aplica).
- `PATCH /users/{id}/shift` → `employees.in_shift`.

### 5.3 Inventory — `/api/inventory`
- `GET /ingredients` → `tenant.insumos`.
- `POST /ingredients` → crear insumo; si `currentStock > 0` registrar gasto automático.
- `PUT /ingredients/{id}` → actualizar; si stock sube registrar gasto.
- `DELETE /ingredients/{id}` → bloquear si está en receta de producto activo.

### 5.4 Products — `/api/products`
- `GET /` → lista productos con `recipe[]` (recetas + receta_insumo + insumos).
- `POST /` y `PUT /{id}` → upsert producto + receta (y sus ingredientes/cantidades).

### 5.5 Tables — `/api/tables`
- `GET /` → estado de mesas (polling).
- Acciones auxiliares: `/tables/{id}/serve`, `/tables/{id}/bill-request`.

### 5.6 Orders — `/api/orders`
- `POST /` → crear orden y cambiar mesa a `cocinando`.
- `GET /?status=` → listar por estado.
- `PATCH /orders/{id}/ready` → orden listo + mesa servir.

### 5.7 Cashier — `/api/cashier`
- `GET /session`, `POST /open`, `POST /close`.
- `POST /orders/{id}/pay`:
  - Validar stock por receta
  - Descontar insumos
  - Registrar pago y liberar mesa
  - (Opcional) registrar venta para reportes

### 5.8 Reports — `/api/reports`
- `GET /sales`, `GET /inventory`, `GET /finance`, `POST /expenses`.

## 6) Flujo “Crear tienda” (automatizado desde panel superadmin)
1) Superadmin llama `POST /api/super-admin/stores`.
2) Backend crea usuario owner en Supabase Auth con `service_role`.
3) Backend ejecuta SQL `select public.create_store_tenant(tenant_id, name, plan, owner_user_id, adminName, actor_user_id)`.
4) Backend responde (sin exponer secrets). Password inicial: preferir invite/reset.

## 7) Configuración (`.env.example`)
Ver `.env.example` para variables requeridas: DB URL, Supabase URL, keys, tenant routing y los mapas JSON `TENANT_ORIGINS_JSON` y `TENANT_HOST_MAP_JSON`.

## 8) Migraciones (Opción A)
- Mantener migrations SQL versionadas.
- Aplicarlas a:
  - `public` (una vez)
  - cada schema tenant (loop + `schema_migration_history`)

## 9) Tests mínimos
- Unit: resolver tenant por Host/header.
- Integration: crear 2 schemas, insertar y validar aislamiento.
- Auth: validar rechazo de usuario no superadmin en endpoints superadmin.

## 10) Orden recomendado de implementación
1) DB: script base (public + función provisioning).
2) Seguridad centralizada (JWKS) y dependencias FastAPI:
  - Implementar `JWKSManager` para cachear JWKS desde `SUPABASE_JWKS_URL`.
  - Añadir `get_current_user()` y `get_current_superadmin()` como dependencias reutilizables.
3) Tenant middleware + `get_db()` con `search_path`:
  - Crear middleware ASGI que extraiga claims validados y ponga `request.state.tenant_id`/`tenant_schema`.
  - Refactorizar `get_db()` para ejecutar `SELECT set_config('search_path', :sp, true)` al abrir la sesión cuando exista `tenant_schema`.
4) Replantear routers para usar dependencias centralizadas y no emitir/validar tokens localmente:
  - `super-admin`: dejar solo CRUD de tenants y uso de `Depends(get_current_superadmin)`.
  - `auth`: eliminar comparaciones de password en texto plano; decidir Opción A (pin local con hash) o B (empleados en Supabase Auth).
5) Endpoints superadmin `/stores` (provisioning) — invocar RPC `public.create_store_tenant(...)` y, opcionalmente, crear owner vía Admin API con `SUPABASE_SERVICE_ROLE_KEY`.
6) Endpoints inventory/products/tables/orders/cashier.
7) Reports.

## 10.1) Estado actual (13 Ene 2026)

Completado (Supabase/SQL):
- [x] JWKS de Supabase verificado (endpoint accesible).
- [x] Bootstrap SQL aplicado (`sql/provisioning/base_setup.sql`) y función `public.create_store_tenant(...)` operativa.
- [x] Policies de Storage corregidas/aplicadas (sin `CREATE POLICY IF NOT EXISTS`, policies separadas por acción).
- [x] Tenant demo creado (`tenant_000001`).
- [x] Seed mock disponible para `tenant_000001` (`sql/provisioning/seed_tenant_000001_mock.sql`).

Backend (progreso reciente):
- Settings: `DATABASE_URL` y `MASTER_DATABASE_URL` ya están declaradas en `Settings` (Pydantic no las ignora).
- DB: `get_db()` es una dependencia generator válida y aplica `search_path` cuando existe `request.state.tenant_schema`.
- Auth: `decode_supabase_token()` valida JWT Supabase con `RS256` (JWKS).
- Tests: se corrigió el hook `pytest_ignore_collect` para la firma nueva (`collection_path`) y se evitó conectar drivers Postgres contra DSNs SQLite en unit tests.

Pendiente (backend): sigue aplicando lo marcado en FASE 1–5 más abajo (TenantMiddleware, CORS dinámico, provisioning y QR).

## Decisiones confirmadas (Opción A - Owner vía Supabase + QR empleados)

- Owner (administrador de tienda) será creado y gestionado automáticamente por el backend usando la Supabase Admin API con la `service_role` key. El onboarding usará el flujo de invitación/reset de Supabase.
- Storage: bucket `tenant-qrs` con prefijo por tenant `tenant_{tenant_id}/qr/{employee_id}.png`. Usar `employee_id` para privacidad.
- Formato QR: token UUID almacenado en `employees.qr_token`. El backend genera la imagen QR y hace upload al bucket.
- Expiración y regeneración: QR regenerable por admin; caduca a 90 días. El sistema enviará aviso previo configurable (p.ej. 7 días antes).
- Login al escanear: el cliente envía token a `POST /api/auth/login-qr`; el backend valida token + tenant y emite JWT propio con expiración (p.ej. 8h).
- Migraciones: se seguirá con migraciones versionadas (Alembic) aplicadas primero en `public` y luego al nuevo schema creado por `create_store_tenant`.

## Siguiente paso inmediato

- Crear `.env.example` con las variables necesarias para Supabase, JWT y QR (p.ej. `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `QR_BUCKET`, `QR_EXPIRY_DAYS`, `JWT_SECRET`, `JWT_EXP_HOURS`, `TENANT_HEADER`).
- Implementar el skeleton del endpoint `POST /api/super-admin/stores` que invoque `select public.create_store_tenant(...)` y, opcionalmente, cree/invite al owner vía Supabase Admin API.

---

## Referencia — Supabase Data API (PostgREST/RPC)

Este proyecto sigue **Opción A (backend-only)**:
- El frontend no debe consumir `/rest/v1` directamente.
- El backend conecta a Postgres por `DATABASE_URL` y ajusta `search_path` por tenant.
- Supabase Data API se mantiene “hardened” (sin permisos para `anon/authenticated`) y se usa solo como referencia/inspección y para RPC internas.

### OpenAPI (cómo obtenerlo)

- `GET <SUPABASE_URL>/rest/v1/`
- Header: `Accept: application/openapi+json`
- Recomendado server-side con `SUPABASE_SERVICE_ROLE_KEY`.

### Endpoints descubiertos (schema `public`)

Tablas expuestas en OpenAPI:
- `/tenants` → `public.tenants`
- `/tenant_users` → `public.tenant_users`
- `/superadmins` → `public.superadmins`
- `/schema_migration_history` → `public.schema_migration_history`

RPC disponibles:
- `POST /rpc/create_store_tenant`
- `POST /rpc/provision_tenant`
- `GET|POST /rpc/is_superadmin`
- `GET|POST /rpc/is_owner_of_tenant`
- `POST /rpc/add_superadmin_by_email`

Ver documentación interna: `docs/supabase-data-api-public.md`.

Si confirmas, procedo a crear `.env.example` y luego el skeleton del endpoint.

---

## FASES DE IMPLEMENTACIÓN (Plan de Acción)

### FASE 0: Supabase/SQL (Completado)
**Objetivo:** dejar listo Supabase (DB + provisioning + Storage) antes del refactor de backend.

- [x] Crear/aplicar bootstrap SQL (`public.*` + `public.create_store_tenant(...)`).
- [x] Aplicar policies de Supabase Storage para bucket de QRs.
- [x] Crear tenant demo y validar creación de schema.
- [x] Preparar seed mock para validar flujos con datos.

### FASE 1: Configuración Base + Middleware de Tenant + CORS
**Objetivo:** Setup de entorno, resolución de tenant por Host y CORS dinámico.

#### 1.1 Actualizar `backend/app/core/config.py`
- Agregar campos a `Settings`:
  - `TENANT_ORIGINS_JSON: str` → parsear JSON
  - `TENANT_HOST_MAP_JSON: str` → parsear JSON
  - `BASE_DOMAIN: str`
  - `ALLOWED_HOSTS: List[str]`
  - `JWT_SECRET: str`
  - `JWT_EXP_HOURS: int`
  - `QR_BUCKET: str`
  - `QR_EXPIRY_DAYS: int`
  - `SUPABASE_SERVICE_ROLE_KEY: str`
  - `SUPABASE_JWKS_URL: str`
  - `JWKS_CACHE_TTL: int`
- Agregar helpers:
  - `get_tenant_origins() -> List[str]`: unión de todos los orígenes del JSON
  - `get_tenant_host_map() -> Dict[str, str]`: parsea `TENANT_HOST_MAP_JSON`

#### 1.2 Crear middleware de tenant en `backend/app/core/middleware/tenant.py`
- Nombre: `TenantMiddleware`
- Lógica:
  - Lee `request.headers.get("Host")`
  - Busca en `settings.get_tenant_host_map()` para obtener `tenant_id`
  - Si no encuentra, responde con 404
  - Guarda en `request.state.tenant_id` y `request.state.tenant_schema`
  - Continúa el request

#### 1.3 Actualizar `backend/main.py`
- Agregar `CORSMiddleware`:
  - `allow_origins = settings.get_tenant_origins()` (unión de JSON)
  - `allow_credentials = True`
  - `allow_methods = ["*"]`
  - `allow_headers = ["*"]`
- Agregar `TrustedHostMiddleware`:
  - `allowed_hosts = list(settings.get_tenant_host_map().keys()) + ["localhost", "127.0.0.1"]`
- Registrar `TenantMiddleware` (debe estar después de CORS/TrustedHost)

#### 1.4 Actualizar `backend/app/database.py` (cuando uses Postgres)
- Modificar `get_db()` para ajustar `search_path`:
  - Si `request.state.tenant_schema` existe, ejecutar:
    ```python
    db.execute(text("SELECT set_config('search_path', :sp, true)"), {"sp": f"{request.state.tenant_schema},public"})
    db.commit()
    ```
  - Luego `yield db`

#### 1.5 Tests básicos
- **Test CORS**: OPTIONS request con `Origin: <tenant_origin>` → debe devolver encabezados correctos
- **Test TrustedHost**: request con `Host` no permitido → 400
- **Test Tenant Routing**: request con Host válido → `request.state.tenant_id` se establece

**Comandos:**
```bash
fastapi dev backend/main.py
pytest tests/ -v
```

**Salida esperada:**
- ✓ CORS dinámico por `TENANT_ORIGINS_JSON`
- ✓ Resolución de tenant por `Host` + `TENANT_HOST_MAP_JSON`
- ✓ `search_path` ajustado por schema
- ✓ Tests pasan sin errores

---

### FASE 2: Autenticación JWT (Supabase JWKS) + Dependencias
**Objetivo:** Validar JWT de Supabase y crear dependencias de autorización.

#### 2.1 Crear servicio JWKS cacheado en `backend/app/core/security.py`
- Clase `JWKSManager`:
  - Descarga JWKS desde `SUPABASE_JWKS_URL` al iniciar
  - Cache con TTL (`JWKS_CACHE_TTL`)
  - Método `validate_token(token: str) -> dict` (claims)

#### 2.2 Dependencia `get_current_user()` en `backend/app/core/security.py`
- Extrae token del header `Authorization: Bearer <token>`
- Valida con JWKS
- Retorna `user_id` (claim `sub`)

#### 2.3 Dependencia `get_current_superadmin()` en `backend/app/core/security.py`
- Usa `get_current_user()`
- Consulta `public.superadmins` para verificar si es superadmin
- Si no, lanza `HTTPException(403, "Not a superadmin")`

#### 2.4 Tests
- **Test JWT válido**: token correcto → extrae `user_id`
- **Test JWT inválido**: token corrupto → rechaza 401
- **Test Superadmin**: usuario en `public.superadmins` → permite
- **Test No Superadmin**: usuario no en tabla → rechaza 403

---

### FASE 3: Routers Supabase + Endpoint de Provisioning
**Objetivo:** Crear estructura de routers y endpoint `POST /api/super-admin/stores`.

#### 3.1 Crear router en `backend/app/routers/supabase/provisioning.py`
- Endpoint `POST /api/super-admin/stores`:
  - Validar superadmin (dependencia)
  - Validar payload (nombre, plan, owner_email)
  - Llamar a `public.create_store_tenant(...)` (ya existe en Supabase)
  - (Opcional) Crear owner en Supabase Auth con `SUPABASE_SERVICE_ROLE_KEY`
  - Responder con store creado (tenant_id, schema_name, etc.)

#### 3.2 Registrar router en `backend/main.py`
- `app.include_router(provisioning.router, prefix="/api/super-admin", tags=["SuperAdmin"])`

#### 3.3 Tests
- **Test sin auth**: rechaza 401
- **Test con auth pero no superadmin**: rechaza 403
- **Test con superadmin válido**: crea store y retorna `tenant_id`

---

### FASE 4: QR + Login de Empleados
**Objetivo:** Generar QR para empleados, subirlos a Storage y permitir login.

#### 4.1 Crear servicio QR en `backend/app/services/qr.py`
- Función `generate_qr_image(data: str) -> bytes`: genera imagen QR
- Función `upload_qr_to_storage(tenant_id: str, employee_id: str, qr_bytes: bytes) -> str`: sube a `tenant-qrs/{tenant_id}/qr/{employee_id}.png`

#### 4.2 Crear endpoint de login QR en `backend/app/routers/auth.py`
- `POST /api/auth/login-qr`:
  - Validar `qr_token` (UUID) en `<tenant_schema>.employees.qr_token`
  - Validar expiración (< `QR_EXPIRY_DAYS`)
  - Emitir JWT propio (backend) con `exp = now() + JWT_EXP_HOURS`
  - Responder con JWT

#### 4.3 Tests
- **Test QR válido**: login exitoso, retorna JWT
- **Test QR expirado**: rechaza 401
- **Test QR no existe**: rechaza 401

---

### FASE 5: Tests de Integración + Documentación
**Objetivo:** Validar flujos completos y documentar.

#### 5.1 Tests de integración
- Crear tienda → generar QR → login con QR
- Aislamientos de schema (datos de tenant_000001 no visible en tenant_000002)

#### 5.2 Documentación
- Actualizar README con setup local y deploy

---

## Checklist de Progreso (Marcar conforme avances)

### FASE 0
- [x] Provisioning SQL aplicado en Supabase
- [x] Storage policies aplicadas
- [x] Tenant demo creado
- [x] Seed mock preparado

### FASE 1
 - [x] Settings actualizado con variables Supabase/tenant/QR (`.env.example` generado)
- [ ] Middleware de tenant creado y registrado
- [ ] CORS dinámico en `main.py`
- [x] `search_path` ajustado en `get_db()` (se aplica cuando `tenant_schema` está resuelto)
- [ ] Tests básicos pasan (CORS, tenant routing)

### FASE 2
- [ ] JWKS cacheado en `security.py`
- [ ] Dependencia `get_current_user()` implementada
- [ ] Dependencia `get_current_superadmin()` implementada
- [ ] Tests de JWT pasan

### FASE 3
- [ ] Router `provisioning.py` creado
- [ ] Endpoint `POST /api/super-admin/stores` funcional
- [ ] Tests de provisioning pasan

### FASE 4
- [ ] Servicio QR implementado
- [ ] Endpoint `POST /api/auth/login-qr` funcional
- [ ] Tests de QR pasan

### FASE 5
- [ ] Tests de integración pasan
- [ ] README actualizado

---

Actualización (15 Ene 2026)
---------------------------
Resumen de cambios aplicados al plan y estado actual:

- Configuración y settings
  - `Settings` ahora carga `(.env, .env.docker)` y acepta `SETTINGS_ENV_FILE`.
  - `MASTER_DATABASE_URL` puede ser suministrada vía alias
    `DOCKER_TEST_MASTER_DATABASE_URL` para entornos Docker de pruebas.

- Tests y flujo local
  - Se introdujo el marker `integration` en `pytest.ini`.
  - El test crítico de tenancy fue marcado como `@pytest.mark.integration`
    y adaptado para leer la URL desde `get_settings()` en lugar de hardcode.
  - Se mantuvo balance entre unit tests (SQLite) y integration tests
    (Postgres Docker) para evitar que la suite lenta afecte ciclos de dev.

- Herramientas y comandos
  - `manage.py` recibió una simplificación de comandos de test: ahora expone
    `test` y `test-all` (se eliminaron `test-unit`, `test-integration` y alias `all_test`).
    segmentada o completa del suite de pruebas.
  - `.env.example` actualizado con notas sobre `.env.docker` y uso de
    `SETTINGS_ENV_FILE` (recomendación: `.env.docker` mínimo, solo DSN de pruebas).

- Decisiones tomadas
  - No cargar `.env` mediante `load_dotenv` en runtime — `get_settings()` es
    la única API de configuración. Esto preserva trazabilidad y evita cargas
    implícitas desde entornos no intencionados.
  - Mantener `DATABASE_URL`/`MASTER_DATABASE_URL` en Settings; evitar
    fallback dinámicos en tiempo de ejecución.

- Pendientes prioritarios (siguiente sprint técnico):
  - Implementar `TenantMiddleware` (resolver tenant por Host/header y setear
    `request.state.tenant_schema`).
  - Implementar `JWKSManager` y dependencias `get_current_user` /
    `get_current_superadmin` para completar Fase 2.

Estos cambios preparan el repo para probar provisioning y middleware sin
romper los ciclos de desarrollo rápido (unit tests), y dejan la puerta
lista para completar las fases del plan original.
