# [DEPRECATED] - Plan: Integración con Supabase CLI

> ⚠️ **ESTE PLAN HA SIDO CONSOLIDADO**  
> Ver el nuevo plan unificado: **[general-plan.instructions.md](general-plan.instructions.md)**

## Redirección

Este documento contiene información histórica valiosa sobre Supabase CLI y migraciones que ha sido integrada en el nuevo enfoque:

### Funcionalidad Migrada
- **Edge Functions**: Ahora parte de PBI-005, PBI-006
- **Email-based management**: Integrado en tenant token system
- **Migraciones**: Metodología preservada, aplicación vía Edge Functions
- **CLI workflows**: Mantenidos para desarrollo local

### Nuevo Enfoque
El trabajo de Supabase CLI continúa, pero ahora forma parte de un plan integral que incluye:

1. **[PBI-001](tasks/PBI-001-tenant-token-system.md)** - Sistema de tokens que mejora la experiencia email-based
2. **[PBI-005](tasks/PBI-005-business-operations-edge-function.md)** - Edge Functions que implementan la lógica de provisioning
3. **[PBI-006](tasks/PBI-006-integration-tests-edge-functions.md)** - Tests que validan el flujo completo CLI → Edge Functions → FastAPI

### Para Trabajo Actual
- **Setup local**: Continuar usando `supabase start` y comandos CLI existentes
- **Migraciones**: Aplicar via `supabase db push` como se documenta aquí  
- **Edge Functions**: Deploy via `supabase functions deploy` 
- **Tests**: Usar Bruno collections actualizadas

---

## Información Histórica Preservada

Las mejores prácticas y workflows de este documento siguen siendo válidos para:
- Desarrollo local con Supabase CLI
- Gestión de migraciones incrementales  
- Email-based user management (ahora con token caching)
- Edge Functions como fachada HTTP

**Para implementación actual**: Ver **[plan maestro unificado](general-plan.instructions.md)**

## Cambio de decisión clave (2026-01-30)
Se adopta oficialmente el uso de *email* como identificador primario para los flujos de creación e invitación de usuarios (superadmins, owners, tenant users). Esto simplifica enormemente la experiencia web del cliente y evita exponer UUIDs en formularios o URLs.

Impactos principales:
- RPCs de provisioning y gestión se actualizarán para aceptar `email` y `name` como parámetros principales (con `user_id` opcional).
- Migraciones SQL deberán añadir y sincronizar columnas `email` y `name` en `public.superadmins` y `public.tenant_users`.
- Edge Functions pasan a validar emails, resolver `user_id` en `auth.users` y llamar a RPCs actualizados.
- Colecciones de prueba (Bruno) y documentación curl actualizadas al nuevo contrato.

## Resumen de decisiones (actualizado)
- Multi‑tenant: **schema‑per‑tenant** usando `search_path` (sin cambios).
- Identificador principal: **email** para creación/invitación (nuevo).
- Estrategia: **Edge Functions** como fachada HTTP + RPCs `SECURITY DEFINER` para DDL/DML privilegiado.
- Migraciones: incrementales, con helpers para lookup/email-sync y triggers.

## Fases y pasos (actualizado)

Fase 0 — Preparación (sin cambios operativos)
- `supabase/config.toml` validado.
- `sql/public.schema.sql` como snapshot de referencia.
- `.env.example` debe contener: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWKS_URL`, `DATABASE_URL`, `MASTER_DATABASE_URL`, `TENANT_HOST_MAP_JSON`, `TENANT_ORIGINS_JSON`, además de `SB_LOCAL_*` para testing local.

Fase 1 — Flujo local con Supabase CLI (sin cambios en comandos)
- `supabase start` para levantar DB y Edge runtime local.
- Usar `supabase migration new` → editar migración → `supabase migration up` o `supabase db push`.

Fase 2 — Migraciones y RPCs (adaptado a email-based)
- Orden recomendado de migraciones:
    1. `tenants` (base)
    2. `superadmins` (+ columna `name`, `email`)
    3. `tenant_users` (+ columnas `name`, `email`, `status`)
    4. `schema_migration_history`
    5. Helpers (email validation, lookup, sync triggers)
    6. RPCs actualizados (create_superadmin, create_store_tenant, create_tenant_user, update_* )

- Cada migración debe ser idempotente y usar `IF NOT EXISTS` para columnas e índices.
- Agregar triggers `sync_email_from_auth()` para auto-popular `email` cuando `user_id` venga presente.
- RPCs deben aceptar `email` y `name` (con `user_id` opcional) y devolver `jsonb` con `email`, `name`, `user_id`, `tenant_id` y `schema_name`.

Fase 3 — Edge Functions (actualización y despliegue)
- Actualizar `_shared/types.ts` para reflejar payloads basados en `email`.
- Edge Functions que llaman a RPCs: validar email, resolver `user_id` con RPC helper si necesario, invocar RPCs actualizados usando `service_role` key.
- Mantener `deno.json` y `import_map.json` sin cambios salvo imports internos.

Fase 4 — Tests y Bruno Collections
- Actualizar `.bru` collections: crear superadmin/tenant/tenant_user usando `email` y `name`.
- Documentar ejemplos curl en `docs/api_testing_examples.md`.

Fase 5 — Deploy gradual
- Aplicar migraciones localmente, ejecutar full test suite (Bruno + SQL checks).
- Hacer `supabase db push --dry-run` y revisar diffs, luego `supabase db push` a remota.
- Deploy Edge Functions con `supabase functions deploy <name>`.

## Notas operativas y recomendaciones
- Backward compatibility: `user_id` se mantiene como FK a `auth.users.id`. Los endpoints aceptan `user_id` opcional para migraciones y scripts internos.
- Seguridad: usar `service_role` key solo en Edge Functions y backend server; nunca en frontend. Edge Functions deben validar y limitar input.
- Auto-id sincronizado: la implementación actual usa `MAX(tenant_id) + 1` para generar `tenant_id`; si se requiere garantía estricta user_id==tenant_id considerar una secuencia compartida o un paso en la RPC que asigne ambos IDs atómicamente.
- Rollback: antes de aplicar a remota, snapshot/backup de la DB y pruebas en staging.

## Entregables (actualizado)
- Migraciones SQL nuevas: `sql/migrations/fix_columns.sql`, `fix_helpers.sql`, `fix_rcps.sql` (ya preparadas en el repo).
- Edge Functions actualizadas: `superadmin_management`, `tenant_management`, `tenant_user_management`.
- Bruno Collections actualizadas en `api_test/Supabase local test/`.
- Documentación: `docs/api_testing_examples.md` y `openmemory.md` actualizados.

## Comandos de ejemplo (resumido)
```bash
# Levantar entorno local
supabase start

# Crear y aplicar migración localmente
supabase migration new add_tenant_user_email
# editar archivo generado -> luego
supabase migration up

# Despliegue Edge Functions
supabase functions deploy superadmin_management
supabase functions deploy tenant_management
supabase functions deploy tenant_user_management

# Dry-run y push a remota
supabase db push --dry-run
supabase db push
```

## Checklist rápida (completa este plan)
- [ ] Aplicar migraciones `fix_columns.sql`, `fix_helpers.sql`, `fix_rcps.sql` en entorno local
- [ ] Desplegar Edge Functions actualizadas y validar con Bruno
- [ ] Ejecutar `supabase db push --dry-run` y revisar
- [ ] Deploy a remota con backup

--
Actualizado para reflejar la decisión de UX: **email-based user management**. Mantener comunicación si quieres que aplique estas migraciones directamente en el entorno local o que despliegue Edge Functions.

Fase 0 — Preparación
- Añadir/validar `supabase/config.toml` en el repo (ya presente).
- Añadir `sql/supabase/public.schema.sql` como snapshot de referencia (ya presente).
- Crear `.env.example` con variables: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWKS_URL`, `DATABASE_URL`, `MASTER_DATABASE_URL`, `TENANT_HOST_MAP_JSON`, `TENANT_ORIGINS_JSON`.

Estado actual (parcialmente completado)
- `supabase/config.toml` validado en el repo (presente).
- `sql/public.schema.sql` añadido como snapshot de referencia.
- Se han creado dos migraciones en `supabase/migrations/`:
  - `supabase/migrations/20260128032536_add_tenants_table.sql`
  - `supabase/migrations/20260128032749_public_tenants_policies.sql`

Nota: Estas migraciones y el snapshot `sql/public.schema.sql` ya existen en el repositorio. Ver la sección "Fase 1 — estado" abajo para recomendaciones sobre su uso con el CLI.

Fase 1 — Flujo local con Supabase CLI
- `supabase start` para levantar DB y Edge runtime local.
- Comandos clave:
  - `supabase start`
  - `supabase db reset`
  - `supabase functions serve`
  - `supabase functions deploy <name>`

Fase 1 — estado
- `supabase start` ya fue usado en el flujo local (completado).
- El entorno local está disponible para aplicar migraciones con el CLI.

Recomendación práctica tras ver el estado actual:
- Para aplicar cambios de esquema usando las herramientas nativas del CLI preferimos usar el flujo de migraciones del propio CLI (`supabase migration new` → editar archivo → `supabase migration up` o `supabase db push`).
- Alternativas para el archivo `sql/public.schema.sql`:
  - No es necesario usar `supabase migration new` para cada cambio: puede convertirse en una migración colocando su contenido en un archivo con nombre timestamp dentro de `supabase/migrations/` y luego aplicarlo con `supabase migration up` o `supabase db push`.
  - Si prefieres ejecutar el SQL directamente, puedes aplicarlo con `psql` o con la funcionalidad de consulta del CLI (ej. comandos que permiten ejecutar SQL contra la DB local), pero el flujo recomendado para trazabilidad es usar `supabase/migrations`.

Resumen corto: sí — puedes usar el Supabase CLI para fase 2. El flujo recomendado es crear/editar migraciones en `supabase/migrations/` (o usar `supabase db pull` para generar un snapshot/migration) y luego aplicar con `supabase migration up` o `supabase db push`.

Fase 2 — Preparación Completa de Base de Datos + Edge Functions

**Objetivo:** Migrar schema incremental validado, implementar RPCs privilegiadas y Edge Functions, probar localmente y deployar a remota de forma controlada.

### 2.1 — Migración Incremental de Tablas (Orden: tenants → superadmins → tenant_users → schema_migration_history)

**Por cada tabla ejecutar:**

1. **Crear migración base:**
   ```bash
   supabase migration new add_<table_name>
   ```

2. **Copiar contenido desde archivos organizados:**
   - Tabla: `sql/tables/<table_name>.sql`
   - Políticas: `sql/migrations/policies/<table_name>_policies.sql`
   
3. **Estructura de migración (template):**
   ```sql
   -- ============================================================================
   -- Migration: add_<table_name>
   -- Description: Create <table_name> with RLS policies and security hardening
   -- ============================================================================
   
   -- 1. Create table
   CREATE TABLE public.<table_name> (
     -- campos...
   );
   
   -- 2. Enable RLS
   ALTER TABLE public.<table_name> ENABLE ROW LEVEL SECURITY;
   
   -- 3. Create deny-all policy (backend-only posture)
   DROP POLICY IF EXISTS <table_name>_deny_all ON public.<table_name>;
   CREATE POLICY <table_name>_deny_all ON public.<table_name>
     FOR ALL TO anon, authenticated
     USING (false) WITH CHECK (false);
   
   -- 4. Revoke permissions (defense-in-depth)
   REVOKE ALL ON TABLE public.<table_name> FROM anon, authenticated;
   
   -- 5. Grant to service_role (optional, si necesario)
   -- GRANT SELECT, INSERT, UPDATE, DELETE ON public.<table_name> TO service_role;
   ```

4. **Validar localmente:**
   ```bash
   supabase db reset --linked
   supabase migration up
   # Verificar en Dashboard o con psql
   ```

5. **Push a remota (dry-run primero):**
   ```bash
   supabase db push --dry-run --linked
   # Revisar output
   supabase db push --linked
   ```

6. **Criterios de aceptación:**
  - [x] Tabla creada en `public` schema
  - [x] RLS habilitado
  - [x] Policy `deny_all` aplicada
  - [x] Permisos revocados de anon/authenticated
  - [x] No errores en logs de Supabase

**Orden de ejecución:**
1. ✅ `tenants` (tabla base, sin FK)
2. ✅ `superadmins` (sin FK)
3. ✅ `tenant_users` (FK a tenants)
4. ✅ `schema_migration_history` (sin FK)

---

**Actualización (28 Ene 2026):**
- Estado: todas las tablas (`tenants`, `superadmins`, `tenant_users`, `schema_migration_history`) y sus políticas asociadas fueron migradas y validadas localmente.
- Observaciones: Las migraciones se aplicaron siguiendo el patrón "tabla primero, política después"; no se detectaron errores en los logs locales. Las siguientes fases pueden continuar (helper functions, triggers, RPCs, Edge Functions, tests de integración y push remoto).
 - Verificación adicional: la política `tenants_deny_all` en `public.tenants` fue inspeccionada y el resultado de prueba muestra:

  | schemaname | tablename | policyname       | permissive | roles                | cmd | qual  | with_check |
  | ---------- | --------- | ---------------- | ---------- | -------------------- | --- | ----- | ---------- |
  | public     | tenants   | tenants_deny_all | PERMISSIVE | {anon,authenticated} | ALL | false | false      |

  - Resultado: Prueba exitosa — la política `tenants_deny_all` está aplicada y opera en modo deny-by-default para `anon` y `authenticated`.


### 2.2 — Funciones Auxiliares (Triggers de Integridad)

**Objetivo:** Mantener en DB las funciones que protegen invariantes y auditoría.

**Estado: ✅ COMPLETADO (30 Ene 2026)**

**Migraciones aplicadas:**
- `20260128184443_add_helper_function.sql` — funciones `set_updated_at()` y `tenants_block_schema_mutation()`
- `20260128184503_add_triggers_table.sql` — triggers para `public.tenants`
- `20260129000000_fix_tenants_block_mutation_trigger.sql` — fix para eliminar verificación redundante de `schema_name`
- `20260129222126_update_functions.sql` — actualización final del trigger

**Archivos fuente:**
- `sql/helpers/functions.sql` — definiciones de funciones helper

**Fix aplicado:** La función `tenants_block_schema_mutation()` verificaba `schema_name`, pero esta columna es `GENERATED ALWAYS AS` (calculada desde `tenant_id`). Postgres ya prohíbe actualizarla manualmente, así que el trigger lanzaba error P0001 innecesariamente. Se eliminó esa verificación, dejando solo la de `tenant_id`.

---

### 2.3 — RPCs Privilegiadas (SECURITY DEFINER)

**Objetivo:** Crear funciones SQL con privilegios elevados para operaciones DDL/DML críticas.

**Estado: ✅ COMPLETADO (30 Ene 2026) - EXPANSIÓN COMPLETA**

**Migraciones aplicadas (25+ RPCs total):**
- `20260128190230_add_rpc_create_store_tenant.sql` — RPC inicial de provisioning
- `20260128190240_add_rpc_manage_superadmins.sql` — RPC para superadmins
- `20260129221655_add_tenant_schema_template.sql` — función `apply_tenant_template()`
- `20260129222024_update_create_tenant_function.sql` — update para usar template
- `20260130015709_fix_tenant_rpcs_bigint.sql` — consistencia BIGINT
- `20260130194443_add_create_superadmin.sql` — CRUD superadmins
- `20260130194638_add_pause_superadmin.sql` — lifecycle superadmins
- `20260130201217_add_create_tenant_user.sql` — CRUD tenant users
- `20260130201822_add_get_schema_migrations.sql` — migration tracking
- `20260130201834_add_record_schema_migrations.sql` — migration recording
- `20260130202410_add_get_superadmin_management.sql` — superadmin lists
- `20260130202455_add_get_tenant_management.sql` — tenant lists
- `20260130213023_fix_get_tenant_management.sql` — parameter fixes
- `20260130213205_fix_get_superadmins_management.sql` — field alignment

**Archivos fuente (25+ RPCs):**
- `sql/rcps/create_store_tenant.sql` — RPC de provisioning completo
- `sql/rcps/add_superadmin.sql` — RPC de gestión de superadmins
- `sql/rcps/get_tenants.sql`, `sql/rcps/get_superadmins.sql` — list operations
- `sql/rcps/get_tenant_users.sql` — tenant user management
- `sql/rcps/record_schema_migration.sql` — migration tracking
- `sql/templates/tenant_schema_template.sql` — plantilla de tablas tenant

**Funcionalidad implementada:**

1. **Tenant Management (5 RPCs):**
   - `create_store_tenant()` — Provisioning completo + schema creation
   - `update_store_tenant()` — Metadata updates
   - `pause_store_tenant()` / `resume_store_tenant()` — Lifecycle
   - `get_tenants()` — List with pagination and filtering

2. **Superadmin Management (5 RPCs):**
   - `create_superadmin()` — Add new superadmin
   - `update_superadmin()` — Update superadmin data
   - `pause_superadmin()` / `resume_superadmin()` — Lifecycle
   - `get_superadmins()` — List all superadmins

3. **Tenant User Management (5 RPCs):**
   - `create_tenant_user()` — Add user to tenant
   - `update_tenant_user()` — Update tenant user
   - `pause_tenant_user()` / `resume_tenant_user()` — Lifecycle
   - `get_tenant_users()` — List users for tenant

4. **Schema Management (3 RPCs):**
   - `apply_tenant_template()` — Crea las 9 tablas del tenant
   - `record_schema_migration()` — Track migrations
   - `get_schema_migrations()` — List migration history

**Verificación exitosa:**
```sql
SELECT public.create_store_tenant(1, 'Test Store', 'basic', NULL, 'Admin', 'admin@test.com');
-- Resultado: {"name": "Test Store", "plan": "basic", "tenant_id": 1, "created_at": "...", "schema_name": "tenant_000001"}

\dt tenant_000001.*
-- Lista las 9 tablas correctamente creadas
```

**Patrón técnico establecido:**
- Consistent `BIGINT` para todos los ID parameters
- `jsonb` return types para structured responses
- `SECURITY DEFINER` con `SET search_path = public` para security
- Input validation y error handling completo

---

### 2.4 — Edge Functions (Orquestación y Seguridad)

**Objetivo:** Implementar capa de lógica de negocio que invoca RPCs y maneja secretos.

**Estado: ✅ COMPLETADO (30 Ene 2026) - 5 EDGE FUNCTIONS OPERATIVAS**

1. **Estructura de carpetas implementada:**
   ```
   supabase/functions/
   ├── provisioning/                    # ✅ Tenant schema creation workflows
   │   ├── index.ts
   │   ├── deno.json
   │   └── .npmrc
   ├── tenant_management/               # ✅ Full CRUD tenant lifecycle
   │   ├── index.ts 
   │   ├── deno.json
   │   └── .npmrc
   ├── superadmin_management/           # ✅ Full CRUD superadmin management
   │   ├── index.ts
   │   ├── deno.json
   │   └── .npmrc
   ├── tenant_user_management/          # ✅ Full CRUD tenant user management
   │   ├── index.ts
   │   ├── deno.json
   │   └── .npmrc
   ├── schema_management/               # ✅ Migration tracking and schema status
   │   ├── index.ts
   │   ├── deno.json
   │   └── .npmrc
   └── _shared/                         # ✅ Shared utilities and types
       ├── supabase-client.ts
       ├── types.ts
       ├── types_tenant_management.ts
       ├── types_superadmin_management.ts
       ├── types_tenant_user_management.ts
       └── types_schema_management.ts
   ```

2. **Edge Functions validadas y operativas:**

   **A. `tenant_management/index.ts`**
   - Actions: `create`, `update`, `pause`, `resume`, `list`
   - Invoca RPCs: `create_store_tenant`, `update_store_tenant`, `pause_store_tenant`, `resume_store_tenant`, `get_tenants`
   - Validación: conditional por action type
   - Status: ✅ Boot OK, todos los endpoints funcionando

   **B. `superadmin_management/index.ts`**
   - Actions: `create`, `update`, `pause`, `resume`, `list`
   - Invoca RPCs: `create_superadmin`, `update_superadmin`, `pause_superadmin`, `resume_superadmin`, `get_superadmins`
   - Validación: conditional user_id validation
   - Status: ✅ Boot OK, todos los endpoints funcionando

   **C. `tenant_user_management/index.ts`**
   - Actions: `create`, `update`, `pause`, `resume`, `list`
   - Invoca RPCs: tenant user management RPCs
   - Validación: tenant_id always required
   - Status: ✅ Boot OK, todos los endpoints funcionando

   **D. `schema_management/index.ts`**
   - Actions: `record`, `status`
   - Invoca RPCs: `record_schema_migration`, `get_schema_migrations`
   - Schema migration tracking
   - Status: ✅ Boot OK, todos los endpoints funcionando

   **E. `provisioning/index.ts`**
   - Full tenant provisioning workflows
   - Schema creation and template application
   - Status: ✅ Boot OK, provisioning completo funcional

3. **Type System completo implementado:**
   ```typescript
   // Conditional validation pattern establecido
   if (payload.action !== "list") {
     if (!payload.tenant_id || typeof payload.tenant_id !== "number") {
       return errorResponse("invalid_tenant_id", "tenant_id required for this action", 400);
     }
   }
   ```

4. **Testing completado:**
   ```bash
   # ✅ Todas las funciones arrancan sin errores
   supabase functions serve
   
   # ✅ Tests via Bruno API collections validados
   curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
     -H 'Authorization: Bearer <SERVICE_ROLE_KEY>' \
     -H 'Content-Type: application/json' \
     -d '{"action": "list"}'
   ```

5. **Shared utilities operativas:**
   - `supabase-client.ts`: Cliente reutilizable con service_role
   - Comprehensive error handling y CORS setup
   - Type-safe RPC calling patterns
   - Automatic environment detection (local vs production)

6. **Fixes críticos aplicados:**
   - ✅ Import resolution: corregidos imports de archivos inexistentes
   - ✅ Type safety: eliminado `as any`, implementado type narrowing
   - ✅ Optional fields: `tenant_id`, `user_id` opcionales en base types
   - ✅ Conditional validation: validación por action type
   - ✅ Boot errors: resueltos todos los "Worker failed to boot" errors

---

### 2.5 — Pruebas Locales Completas

**Estado: ✅ COMPLETADO (30 Ene 2026)**

**Checklist de validación:**

- [✅] Todas las tablas creadas y con RLS
- [✅] Políticas deny-all aplicadas
- [✅] Funciones auxiliares (triggers) funcionando
- [✅] RPCs creadas y ejecutables con service_role
- [✅] Edge Functions desplegadas localmente
- [✅] Flujo end-to-end: crear tenant → verificar schema creado
- [✅] Flujo end-to-end: agregar superadmin → verificar en tabla
- [✅] No hay errores en logs de Supabase local
- [✅] Secrets no expuestos (usar `.env` local)
- [✅] TypeScript compilation sin errores
- [✅] Import map resolution funcionando
- [✅] Edge Functions boot sin "Worker failed to boot" errors

**Comandos de prueba ejecutados exitosamente:**
```bash
# Reset completo
supabase db reset --linked

# Aplicar todas las migraciones (47 total)
supabase migration up

# Verificar schema
psql $DATABASE_URL -c "\dt public.*"

# Probar Edge Functions
supabase functions serve

# Test specific endpoints via Bruno API collections
curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
  -H 'Authorization: Bearer <SERVICE_ROLE_KEY>' \
  -H 'Content-Type: application/json' \
  -d '{"action": "list"}'
```

**Resultados validación:**
- ✅ 47 migraciones aplicadas sin errores
- ✅ Todas las tablas `public.*` creadas correctamente
- ✅ Políticas RLS operativas en deny-by-default
- ✅ Edge Functions arrancan y responden correctamente
- ✅ RPCs funcionando con respuestas JSON estructuradas
- ✅ Tenant schema creation completamente funcional

---

### 2.6 — Deploy Gradual a Remota

**Proceso:**

1. **Backup de DB remota (si existe data):**
   ```bash
   supabase db dump --linked > backup_$(date +%Y%m%d).sql
   ```

2. **Push de migraciones (dry-run primero):**
   ```bash
   supabase db push --dry-run --linked
   # Revisar output cuidadosamente
   supabase db push --linked
   ```

3. **Deploy de Edge Functions:**
   ```bash
   supabase functions deploy create-tenant --project-ref <PROJECT_REF>
   supabase functions deploy manage-superadmins --project-ref <PROJECT_REF>
   ```

4. **Verificar en Dashboard:**
   - Tablas en Database
   - Políticas en Authentication → Policies
   - Edge Functions en Functions
   - Logs sin errores

5. **Smoke test en producción:**
   ```bash
   curl -X POST 'https://<PROJECT_REF>.supabase.co/functions/v1/create-tenant' \
     -H 'Authorization: Bearer <SERVICE_ROLE_KEY>' \
     -H 'Content-Type: application/json' \
     -d '{"tenant_id": 1, "name": "Production Test", "plan": "basic"}'
   ```

---

### 2.7 — Documentación de Fase 2

Crear/actualizar:
- `docs/edge-functions.md` - Descripción de cada función y sus parámetros
- `docs/rpc-reference.md` - Documentación de RPCs privilegiadas
- `.env.example` - Añadir variables de Edge Functions
- `README.md` - Actualizar sección de setup con nuevos comandos

Fase 3 — Reorganización del Backend Python (FastAPI Minimalista)

**Objetivo:** Convertir backend FastAPI en coordinador/router que delega lógica a Edge Functions, manteniendo solo middleware esencial y validaciones de seguridad. **Estrategia por fases: Public schema primero, luego tenant-specific.**

### 3.1 — Refactor Endpoints Schema Public (PRIMERA PRIORIDAD)

**Patrón de transformación:**

**ANTES (lógica en backend):**
```python
@router.post("/stores")
async def create_store(data: CreateStoreRequest, db: Session = Depends(get_db), user = Depends(get_current_superadmin)):
    # Validación
    # Lógica de negocio compleja
    # INSERT manual en DB
    # Manejo de errores
    return {"tenant_id": tenant.id}
```

**DESPUÉS (delega a Edge Function existente):**
```python
@router.post("/stores")
async def create_store(data: CreateStoreRequest, user = Depends(get_current_superadmin)):
    """Proxy to tenant_management Edge Function - create action"""
    return await edge_client.call_function(
        "tenant_management",
        {
            "action": "create",
            "tenant_id": data.tenant_id,
            "name": data.name,
            "plan": data.plan,
            "owner_user_id": data.owner_user_id,
            "admin_name": data.admin_name,
            "owner_email": data.owner_email
        }
    )
```

**Enfoque:** Comenzar adaptando endpoints que ya tienen RPCs y Edge Functions operativas en schema `public`. Estos ya están completamente implementados y validados.

**Endpoints Target (Schema Public):**

1. **SuperAdmin Management** → `superadmin_management` Edge Function
   - `GET /api/v1/superadmin/tenants/` → Action `list`
   - `POST /api/v1/superadmin/tenants/` → Action `create`  
   - `PATCH /api/v1/superadmin/tenants/{slug}` → Action `update`
   - `DELETE /api/v1/superadmin/tenants/{slug}` → Action `pause`
   - `POST /api/v1/superadmin/stores` → `tenant_management` Edge Function

2. **Tenant User Management** → `tenant_user_management` Edge Function
   - `POST /api/v1/admin/users/` → Action `create`
   - `GET /api/v1/admin/users/` → Action `list`
   - `DELETE /api/v1/admin/users/{id}` → Action `pause`

**Autenticación: Delegar a Supabase Auth**
- ❌ **ELIMINAR** endpoints de auth propios: `/auth/login`, `/auth/register`, `/auth/logout`
- ✅ **USAR** Supabase Auth directamente desde frontend
- ✅ **MANTENER** solo validación JWT en dependencies FastAPI para endpoints que lo requieran

### 3.2 — Implementación Cliente Edge Functions (REUTILIZAR EXISTENTE)

**Objetivo:** Crear un cliente Python que reutilice la infraestructura Edge Functions ya implementada y validada.

**Archivo:** `backend/app/core/edge_client.py`
```python
import httpx
from typing import Any, Dict, Optional, Literal
from backend.app.core.config import get_settings

class EdgeFunctionClient:
    def __init__(self):
        settings = get_settings()
        self.base_url = settings.SUPABASE_URL
        self.service_role_key = settings.SUPABASE_SERVICE_ROLE_KEY
    
    async def call_function(
        self, 
        function_name: Literal[
            "tenant_management", 
            "superadmin_management", 
            "tenant_user_management",
            "schema_management",
            "provisioning"
        ], 
        payload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call Supabase Edge Function with service_role privileges"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/functions/v1/{function_name}",
                headers={
                    "Authorization": f"Bearer {self.service_role_key}",
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()

# Singleton instance
edge_client = EdgeFunctionClient()
```

### 3.3 — Eliminación de Endpoints Auth Propios

**Estrategia:** Eliminar completamente los endpoints de autenticación del backend y delegar todo a Supabase Auth desde frontend.

**Archivos a modificar:**

1. **`backend/app/routers/public/auth.py`** → **DEPRECAR COMPLETAMENTE**
2. **Frontend** debe usar directamente:
   - `supabase.auth.signInWithPassword()` para login
   - `supabase.auth.signUp()` para register  
   - `supabase.auth.signOut()` para logout
   - `supabase.auth.getUser()` para obtener usuario actual

**Documentación a añadir:**
```markdown
## Migración de Auth

### ANTES (Backend + Frontend)
```js
// Frontend llamaba al backend
const response = await fetch('/api/v1/auth/login', {
  method: 'POST',
  body: JSON.stringify({ username, password })
});
```

### DESPUÉS (Solo Supabase Auth)
```js
// Frontend llama directamente a Supabase
const { data, error } = await supabase.auth.signInWithPassword({
  email: username,
  password: password
});
```

### 3.4 — Fase Tenant-Specific: Edge Functions para Inventario

**Objetivo:** Crear nuevas Edge Functions para operaciones que requieren `search_path` específico del tenant.

**Nuevas Edge Functions a Implementar:**

1. **`inventory_management/`**
   - Actions: `create_ingredient`, `list_ingredients`, `update_ingredient`, `delete_ingredient`
   - Actions: `create_product`, `list_products`, `update_product`, `delete_product`
   - **Requiere:** RPCs con `SET search_path = 'tenant_XXXXXX', public`

2. **`orders_management/`**
   - Actions: `create_order`, `list_orders`, `update_order_status`, `add_product_to_order`
   - **Requiere:** RPCs con lógica de estado de mesas y órdenes

3. **`tables_management/`**
   - Actions: `list_tables`, `create_table`, `update_table_status`, `occupy_table`
   - **Requiere:** RPCs con manejo de estado en tiempo real

4. **`reports_management/`**
   - Actions: `daily_report`, `dashboard_data`, `sales_analytics`
   - **Requiere:** RPCs con agregaciones complejas por tenant

### 3.5 — Migraciones SQL para Tenant-Specific RPCs

**Objetivo:** Crear RPCs que trabajen dentro de schemas específicos de tenant usando `search_path`.

**Template RPC para Operaciones Tenant-Scoped:**

```sql
-- Template: tenant-scoped RPC
CREATE OR REPLACE FUNCTION public.tenant_inventory_operation(
    tenant_schema TEXT,
    operation_type TEXT,
    operation_data JSONB
) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    result JSONB;
BEGIN
    -- Validar que el tenant_schema existe
    IF NOT EXISTS (
        SELECT 1 FROM public.tenants 
        WHERE schema_name = tenant_schema AND status = 'active'
    ) THEN
        RETURN jsonb_build_object(
            'success', false,
            'error', 'invalid_tenant',
            'message', 'Tenant not found or inactive'
        );
    END IF;
    
    -- Cambiar al schema del tenant
    EXECUTE format('SET LOCAL search_path = %I, public', tenant_schema);
    
    -- Ejecutar operación según tipo
    CASE operation_type
        WHEN 'list_ingredients' THEN
            SELECT jsonb_agg(
                jsonb_build_object(
                    'id', id,
                    'nombre', nombre,
                    'stock_actual', stock_actual,
                    'unidad_medida', unidad_medida,
                    'precio_unitario', precio_unitario
                )
            ) INTO result
            FROM insumos
            ORDER BY nombre;
            
        WHEN 'create_ingredient' THEN
            INSERT INTO insumos (nombre, stock_actual, unidad_medida, precio_unitario)
            VALUES (
                operation_data->>'nombre',
                (operation_data->>'stock_actual')::DECIMAL,
                operation_data->>'unidad_medida',
                (operation_data->>'precio_unitario')::DECIMAL
            )
            RETURNING jsonb_build_object(
                'id', id,
                'nombre', nombre,
                'success', true
            ) INTO result;
            
        -- Más operaciones...
        ELSE
            result := jsonb_build_object(
                'success', false,
                'error', 'invalid_operation',
                'message', 'Operation type not supported'
            );
    END CASE;
    
    RETURN COALESCE(result, jsonb_build_object('success', true, 'data', '[]'::jsonb));
EXCEPTION
    WHEN OTHERS THEN
        RETURN jsonb_build_object(
            'success', false,
            'error', 'sql_error',
            'message', SQLERRM
        );
END;
$$;
```

**Migraciones a Crear:**

1. `add_tenant_inventory_rpcs.sql`
2. `add_tenant_orders_rpcs.sql`  
3. `add_tenant_tables_rpcs.sql`
4. `add_tenant_reports_rpcs.sql`

### 3.6 — Roadmap de Implementación Actualizado

**FASE 3A: Endpoints Schema Public** (Semana 1)
- [ ] Implementar `edge_client.py`
- [ ] Refactorizar SuperAdmin endpoints → Edge Functions existentes
- [ ] Refactorizar Tenant User endpoints → Edge Functions existentes
- [ ] **ELIMINAR** todos los endpoints de auth (`/auth/login`, `/auth/register`, etc.)
- [ ] Documentar migración de auth para frontend
- [ ] Tests de integración con Edge Functions existentes

**FASE 3B: Tenant-Specific RPCs** (Semana 2)
- [ ] Crear migraciones SQL para RPCs tenant-scoped
- [ ] Implementar `tenant_inventory_operation()` RPC
- [ ] Implementar `tenant_orders_operation()` RPC
- [ ] Implementar `tenant_tables_operation()` RPC  
- [ ] Validar RPCs con tenant demo (`tenant_000001`)

**FASE 3C: Tenant-Specific Edge Functions** (Semana 3)
- [ ] Crear Edge Function `inventory_management`
- [ ] Crear Edge Function `orders_management`
- [ ] Crear Edge Function `tables_management`
- [ ] Crear Edge Function `reports_management`
- [ ] Tests end-to-end con datos tenant

**FASE 3D: Backend Integration** (Semana 4)
- [ ] Refactorizar endpoints inventory → nuevas Edge Functions
- [ ] Refactorizar endpoints orders → nuevas Edge Functions
- [ ] Refactorizar endpoints tables → nuevas Edge Functions
- [ ] Refactorizar endpoints reports → nuevas Edge Functions
- [ ] Cleanup endpoints deprecados

### 3.7 — Consideraciones Especiales

**Resolución de Tenant en Edge Functions:**
Las nuevas Edge Functions tenant-specific necesitarán resolver el `tenant_schema` desde:
1. JWT claims (`tenant_id` si está disponible)
2. Header `X-Tenant-ID` desde TenantMiddleware
3. Mapeo en `public.tenant_users` usando `auth.users.id`

**Patrón de Validación Tenant:**
```typescript
// En cada Edge Function tenant-specific
const tenantSchema = await resolveTenantSchema(req.headers, jwt.sub);
if (!tenantSchema) {
    return errorResponse("tenant_not_found", "Cannot resolve tenant", 400);
}

const result = await supabase.rpc('tenant_inventory_operation', {
    tenant_schema: tenantSchema,
    operation_type: payload.action,
    operation_data: payload.data || {}
});
```
   ```

2. **Refactorizar router super-admin:**
   
   Archivo: `backend/app/routers/supabase/super_admin.py` (actualizar)
   ```python
   from fastapi import APIRouter, Depends, HTTPException
   from backend.app.core.security.deps import get_current_superadmin
   from backend.app.core.edge_client import edge_client
   from backend.app.schemas.super_admin import CreateStoreRequest
   
   router = APIRouter(prefix="/super-admin", tags=["SuperAdmin"])
   
   @router.post("/stores")
   async def create_store(
       data: CreateStoreRequest,
       user = Depends(get_current_superadmin)
   ):
       """Create new tenant - delegates to Edge Function"""
       try:
           result = await edge_client.call(
               "create-tenant",
               payload={
                   "tenant_id": data.tenant_id,
                   "name": data.name,
                   "plan": data.plan,
                   "owner_email": data.owner_email
               }
           )
           return result
       except httpx.HTTPStatusError as e:
           raise HTTPException(status_code=e.response.status_code, detail=str(e))
   ```

3. **Actualizar dependencias:**
   - Añadir `httpx` a `requirements.txt` / `pyproject.toml`
   - Actualizar variables en `Settings`: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`

---

### 3.2 — Simplificar Middleware (CORS + Tenant Routing)

**Objetivo:** Mantener solo middleware esencial, delegar validaciones complejas a Edge Functions.

**Archivos a modificar:**

1. **`backend/main.py`**
   ```python
   from fastapi import FastAPI
   from fastapi.middleware.cors import CORSMiddleware
   from fastapi.middleware.trustedhost import TrustedHostMiddleware
   from backend.app.core.config import get_settings
   from backend.app.routers.supabase import super_admin
   
   settings = get_settings()
   
   app = FastAPI(title="SETOI Backend - Edge Function Coordinator")
   
   # CORS Middleware
   app.add_middleware(
       CORSMiddleware,
       allow_origins=settings.get_tenant_origins(),  # Desde TENANT_ORIGINS_JSON
       allow_credentials=True,
       allow_methods=["*"],
       allow_headers=["*"],
   )
   
   # TrustedHost Middleware
   app.add_middleware(
       TrustedHostMiddleware,
       allowed_hosts=settings.get_allowed_hosts()  # Desde ALLOWED_HOSTS
   )
   
   # Registrar routers
   app.include_router(super_admin.router, prefix="/api")
   
   @app.get("/health")
   async def health():
       return {"status": "ok", "mode": "edge-coordinator"}
   ```

2. **Eliminar middleware complejo:**
   - Eliminar `TenantMiddleware` (la resolución de tenant se hace en Edge Functions)
   - Eliminar `get_db()` de endpoints que delegan (solo mantener en endpoints legacy que aún usan DB directamente)

---

### 3.3 — Actualizar Tests del Backend

**Objetivo:** Tests deben validar que el backend delega correctamente, no que ejecuta lógica.

**Estrategia:**

1. **Mock de Edge Functions en tests:**
   
   Archivo: `backend/tests/conftest.py` (añadir)
   ```python
   import pytest
   from unittest.mock import AsyncMock, patch
   
   @pytest.fixture
   def mock_edge_client():
       """Mock EdgeFunctionClient para tests"""
       with patch('backend.app.core.edge_client.edge_client.call', new_callable=AsyncMock) as mock:
           mock.return_value = {"success": True, "data": {"tenant_id": 1, "schema_name": "tenant_000001"}}
           yield mock
   ```

2. **Test de proxy endpoints:**
   
   Archivo: `backend/tests/unit/test_super_admin_router.py`
   ```python
   import pytest
   from fastapi.testclient import TestClient
   from backend.main import app
   from backend.tests.conftest import mock_edge_client
   
   @pytest.mark.asyncio
   async def test_create_store_delegates_to_edge_function(mock_edge_client, authed_client):
       """Verify that create_store calls Edge Function correctly"""
       response = authed_client.post(
           "/api/super-admin/stores",
           json={"tenant_id": 1, "name": "Test Store", "plan": "basic", "owner_email": "owner@test.com"}
       )
       
       assert response.status_code == 200
       mock_edge_client.assert_called_once()
       call_args = mock_edge_client.call_args
       assert call_args[0][0] == "create-tenant"  # function name
       assert call_args[1]["payload"]["name"] == "Test Store"
   ```

3. **Tests de integración con Edge Functions reales:**
   
   Archivo: `backend/tests/integration/test_edge_functions_integration.py`
   ```python
   import pytest
   import httpx
   from backend.app.core.config import get_settings
   
   settings = get_settings()
   
   @pytest.mark.integration
   @pytest.mark.asyncio
   async def test_create_tenant_edge_function_real():
       """Integration test: call real Edge Function (requires Supabase local)"""
       async with httpx.AsyncClient() as client:
           response = await client.post(
               f"{settings.SUPABASE_URL}/functions/v1/create-tenant",
               headers={"Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}"},
               json={"tenant_id": 999, "name": "Integration Test", "plan": "basic"}
           )
           assert response.status_code == 200
           data = response.json()
           assert data["success"] is True
   ```

---

### 3.4 — Actualizar Documentación del Backend

**Archivos a crear/actualizar:**

1. **`docs/backend-architecture.md`**
   - Explicar rol del backend como coordinador
   - Diagrama de flujo: Client → Backend (auth/CORS) → Edge Function → DB
   - Lista de endpoints proxy vs endpoints legacy

2. **`docs/edge-functions-integration.md`**
   - Cómo agregar nuevos endpoints proxy
   - Cómo testear con mock vs real Edge Functions
   - Variables de entorno necesarias

3. **`README.md`**
   - Actualizar sección de arquitectura
   - Añadir comandos de setup para Edge Functions
   - Actualizar ejemplos de uso

---

### 3.5 — Checklist de Finalización Fase 3

- [ ] Cliente Edge Functions (`edge_client.py`) implementado
- [ ] Router super-admin refactorizado (delega a Edge Functions)
- [ ] Middleware simplificado (solo CORS + TrustedHost)
- [ ] Tests unitarios con mocks actualizados
- [ ] Tests de integración con Edge Functions reales
- [ ] Documentación actualizada
- [ ] Variables de entorno en `.env.example`
- [ ] Backend ejecuta sin errores (`fastapi dev backend/main.py`)
- [ ] Tests pasan (`pytest backend/tests/`)

---
- **Filosofía:** Edge Functions manejan toda lógica compleja, backend FastAPI como coordinador.
- **Edge Functions a implementar:**
  - `create-tenant`: reemplaza `public.create_store_tenant()` SQL function
  - `manage-superadmins`: reemplaza `add_superadmin_by_email()`, `is_superadmin()`
  - `tenant-provisioning`: lógica de provisioning completo
  - `qr-management`: generación y gestión de QR codes
  - `tenant-operations`: operaciones CRUD específicas por tenant

- **Flujo de desarrollo Edge Functions:**
  ```bash
  # Crear función
  supabase functions new <function-name>
  
  # Desarrollo local
  supabase functions serve
  
  # Testing local
  curl -X POST 'http://localhost:54321/functions/v1/<function-name>' \
       -H 'Authorization: Bearer <token>' \
       -H 'Content-Type: application/json' \
       -d '{"data": "test"}'
  
  # Deploy
  supabase functions deploy <function-name>
  ```

- **Integración con backend FastAPI:**
  - FastAPI maneja CORS, middleware, routing
  - Edge Functions manejan lógica de negocio y DB operations
  - JWT validation en ambos layers (redundancia segura)

Fase 4 — Integración backend minimalista
- **Objetivo:** Backend FastAPI como coordinador, no como único punto de lógica.
- **Cambios específicos:**
  - `TenantMiddleware` registrado en `backend/main.py` (CORS + routing)
  - `get_db()` aplica `search_path` solo para operaciones que requieren acceso directo
  - **Mayoría de endpoints redirigen a Edge Functions** en lugar de manejar lógica localmente
  - Dependencias de auth (`get_current_user`) como fallback/validación adicional

- **Patrón de endpoint típico:**
  ```python
  @router.post("/stores")
  async def create_store(data: CreateStoreRequest, user = Depends(get_current_superadmin)):
      # Validación mínima en FastAPI
      # Redirect a Edge Function para lógica real
      async with httpx.AsyncClient() as client:
          response = await client.post(
              f"{settings.SUPABASE_URL}/functions/v1/create-tenant",
              headers={"Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}"},
              json={"data": data.dict(), "user_id": user.id}
          )
      return response.json()
  ```

Fase 5 — Tests y CI
- Actualizar `backend/tests/conftest.py` para soportar conexión a DB local con `SUPABASE_LOCAL=true`.
- Tests de integración: crear schema temporal, aplicar migrations, validar aislamiento.
- CI: añadir un job que arranque supabase local o use imagen compatible, aplique migrations y ejecute tests.

Fase 6 — Deploy y migración
- `POST /api/super-admin/stores` debe invocar `public.create_store_tenant(...)`, aplicar migrations al nuevo schema y confirmar estado en `public.tenants`.
- Plan de rollback: snapshot DB antes de RLS masivo.

## Comandos de ejemplo (flujo incremental)
```bash
# Fase 2: Migración por tabla
supabase migration new add_tenants_table
# Editar migración...
supabase db reset --linked  # Reset remota para desarrollo controlado
supabase migration up       # Aplicar localmente
supabase db push --dry-run  # Revisar cambios
supabase db push            # Aplicar a remota

# Continuar con siguiente tabla
supabase migration new add_superadmins_table
# Repetir proceso...

# Fase 3: Edge Functions
supabase functions new create-tenant
supabase functions serve    # Testing local
supabase functions deploy create-tenant

# Validación end-to-end
curl -X POST 'https://<project>.supabase.co/functions/v1/create-tenant' \
     -H 'Authorization: Bearer <service_role_key>' \
     -d '{"name": "test-tenant"}'
```

## Entregables y archivos a añadir/modificar
- **Migraciones incrementales:** `supabase/migrations/202601XX_add_<table>_*.sql`
- **Edge Functions:** `supabase/functions/create-tenant/`, `supabase/functions/manage-superadmins/`, etc.
- **Templates de migración:** con RLS + roles + constraints estándar
- **Backend minimalista:** 
  - `backend/main.py` (middleware + routing a Edge Functions)
  - `backend/app/core/middleware/tenant.py` (TenantMiddleware)
  - `backend/app/core/edge_client.py` (cliente para Edge Functions)
- **Tests adaptados:** `backend/tests/` para validar integración con Edge Functions
- **`.env.example`** actualizado con URLs de Edge Functions

## Security notes
- Nunca commitear `SUPABASE_SERVICE_ROLE_KEY` ni otros secretos.
- RLS must be deny-by-default; grant minimal privileges via roles or functions.

---
Plan creado y registrado en la documentación del repo.

---

## 📋 ACTUALIZACIÓN DEL PLAN - 30 Enero 2026

### Resumen de Cambios Principales

**Enfoque revisado:** Implementación por fases con prioridad en schema `public` y eliminación de auth propio.

#### 🎯 **Nuevas Prioridades**

1. **Priorización por Schema**
   - **FASE 3A:** Endpoints schema `public` primero (SuperAdmin, Tenant Users)
   - **FASE 3B-D:** Tenant-specific después (Inventory, Orders, Tables, Reports)

2. **Eliminación Completa de Auth Propio**
   - ❌ **REMOVER:** `/auth/login`, `/auth/register`, `/auth/logout` del backend
   - ✅ **USAR:** Supabase Auth directamente desde frontend  
   - ✅ **MANTENER:** Solo validación JWT en dependencies FastAPI

3. **Reutilización de Infraestructura Existente**
   - ✅ **APROVECHAR:** 47 migraciones + 25+ RPCs + 5 Edge Functions ya operativas
   - ✅ **CREAR:** Cliente Python `edge_client.py` para reutilizar infraestructura
   - ✅ **NUEVAS:** Edge Functions solo para operaciones tenant-specific

#### 🔄 **Estrategia de Migración**

**Paso 1: Schema Public (Inmediato)**
- Refactorizar endpoints SuperAdmin → Edge Functions existentes
- Refactorizar endpoints Tenant Users → Edge Functions existentes  
- Implementar `edge_client.py` como proxy

**Paso 2: Tenant-Specific RPCs**
- Crear templates RPC con `SET search_path = 'tenant_XXXXXX', public`
- Implementar validación de tenant activo
- Patrón consistente para inventory, orders, tables, reports

**Paso 3: Nuevas Edge Functions Tenant-Scoped**
- `inventory_management`, `orders_management`, `tables_management`, `reports_management`
- Resolución automática de `tenant_schema` desde JWT/headers
- Integración con RPCs tenant-scoped

**Paso 4: Backend Integration**
- Migrar endpoints tenant-specific a nuevas Edge Functions
- Cleanup endpoints deprecados
- Mantener solo coordinación y middleware esencial

#### 📊 **Estado Actual vs Objetivo**

| Componente | Estado Actual | Objetivo |
|------------|---------------|-----------|
| **Schema Public** | ✅ Completo (RPCs + Edge Functions) | ✅ Backend proxy ready |
| **Auth Endpoints** | ❌ Stubs en backend | ✅ Solo Supabase Auth |
| **SuperAdmin** | 🔄 Backend ORM | ✅ Edge Functions proxy |
| **Tenant-Specific** | ❌ Backend directo a DB | ✅ Edge Functions + RPCs |
| **Infrastructure** | ✅ Operativa | ✅ Cliente Python ready |

#### 🚀 **Próximo Paso Inmediato**

**ACCIÓN:** Implementar `backend/app/core/edge_client.py` y comenzar refactor de endpoints SuperAdmin.

**RESULTADO ESPERADO:** Backend FastAPI funcionando como coordinador que delega toda la lógica de schema `public` a Edge Functions existentes, eliminando duplicación de código y aprovechando la infraestructura ya validada.

---
