y # Plan: Integración y flujo local con Supabase CLI

## Objetivo
Proveer un plan concreto para: desarrollar localmente con `supabase` CLI, aplicar RLS por tenant (schema‑per‑tenant), exponer APIs tenant‑seguras vía Edge Functions/RPC y adaptar el backend y tests al flujo local.

## Resumen de decisiones
- Multi‑tenant: **schema‑per‑tenant** usando `search_path` (ya acordado).
- **Estrategia principal: Edge Functions** para toda la lógica posible, minimizando acceso directo a DB.
- **Migraciones incrementales**: crear cada tabla individualmente después de validación completa.
- **Push gradual**: aplicar cambios progresivamente a DB remota con `supabase db push`.
- Cada migración incluye: tabla + roles + RLS + validación antes del push.

## Fases y pasos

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

1. **Crear migración:**
   ```bash
   supabase migration new add_helper_functions
   ```

2. **Copiar contenido:**
   - Fuente: `sql/tables/functions.sql`
   - Incluir: `set_updated_at()`, `tenants_block_schema_mutation()`

3. **Aplicar triggers en migración separada:**
   ```bash
   supabase migration new add_table_triggers
   ```
   
   Contenido:
   ```sql
   -- Trigger para updated_at en tenants
   CREATE TRIGGER update_tenants_updated_at
     BEFORE UPDATE ON public.tenants
     FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();
   
   -- Trigger para inmutabilidad en tenants
   CREATE TRIGGER tenants_immutable_core_fields
     BEFORE UPDATE ON public.tenants
     FOR EACH ROW EXECUTE FUNCTION public.tenants_block_schema_mutation();
   ```

4. **Validar:**
   ```bash
   supabase migration up
   # Probar UPDATE en tenants → debe actualizar updated_at automáticamente
   # Probar cambiar tenant_id → debe rechazar con EXCEPTION
   ```

---

### 2.3 — RPCs Privilegiadas (SECURITY DEFINER)

**Objetivo:** Crear funciones SQL con privilegios elevados para operaciones DDL/DML críticas.

1. **RPC: `create_store_tenant`**
   ```bash
   supabase migration new add_rpc_create_store_tenant
   ```
   
   Contenido:
   ```sql
   CREATE OR REPLACE FUNCTION public.create_store_tenant(
     p_tenant_id bigint,
     p_name text,
     p_plan text DEFAULT 'basic',
     p_owner_user_id uuid DEFAULT NULL,
     p_admin_name text DEFAULT NULL,
     p_admin_email text DEFAULT NULL
   )
   RETURNS jsonb
   LANGUAGE plpgsql
   SECURITY DEFINER
   SET search_path = public
   AS $$
   DECLARE
     v_schema_name text;
     v_result jsonb;
   BEGIN
     -- Validación básica
     IF p_tenant_id < 1 THEN
       RAISE EXCEPTION 'tenant_id must be >= 1';
     END IF;
     
     -- Calcular schema_name
     v_schema_name := 'tenant_' || lpad(p_tenant_id::text, 6, '0');
     
     -- Insertar en public.tenants
     INSERT INTO public.tenants (tenant_id, name, plan, created_by, meta)
     VALUES (
       p_tenant_id,
       p_name,
       p_plan,
       p_owner_user_id,
       jsonb_build_object('adminName', p_admin_name, 'adminEmail', p_admin_email)
     );
     
     -- Crear schema dinámicamente
     EXECUTE format('CREATE SCHEMA IF NOT EXISTS %I', v_schema_name);
     
     -- Aplicar plantilla de tablas tenant (aquí ejecutar DDL necesario)
     -- TODO: implementar aplicación de migrations o templates SQL
     
     -- Registrar en schema_migration_history
     INSERT INTO public.schema_migration_history (schema_name, migration_name, applied_by)
     VALUES (v_schema_name, 'initial_setup', p_owner_user_id);
     
     -- Construir respuesta
     v_result := jsonb_build_object(
       'tenant_id', p_tenant_id,
       'schema_name', v_schema_name,
       'name', p_name,
       'plan', p_plan,
       'created_at', now()
     );
     
     RETURN v_result;
   EXCEPTION
     WHEN OTHERS THEN
       RAISE EXCEPTION 'Error creating tenant: %', SQLERRM;
   END;
   $$;
   
   -- Revocar acceso público, solo service_role puede ejecutar
   REVOKE ALL ON FUNCTION public.create_store_tenant FROM PUBLIC;
   GRANT EXECUTE ON FUNCTION public.create_store_tenant TO service_role;
   ```

2. **RPC: `add_superadmin`**
   ```bash
   supabase migration new add_rpc_manage_superadmins
   ```
   
   Contenido:
   ```sql
   CREATE OR REPLACE FUNCTION public.add_superadmin(
     p_user_id uuid,
     p_email text
   )
   RETURNS jsonb
   LANGUAGE plpgsql
   SECURITY DEFINER
   SET search_path = public
   AS $$
   DECLARE
     v_result jsonb;
   BEGIN
     INSERT INTO public.superadmins (user_id, email, is_active)
     VALUES (p_user_id, p_email, true)
     ON CONFLICT (user_id) DO UPDATE SET email = EXCLUDED.email, is_active = true;
     
     v_result := jsonb_build_object('user_id', p_user_id, 'email', p_email, 'is_active', true);
     RETURN v_result;
   END;
   $$;
   
   REVOKE ALL ON FUNCTION public.add_superadmin FROM PUBLIC;
   GRANT EXECUTE ON FUNCTION public.add_superadmin TO service_role;
   ```

3. **Validar RPCs:**
   ```bash
   supabase migration up
   # Probar con psql o Dashboard
   SELECT public.create_store_tenant(1, 'Test Store', 'basic', NULL, 'Admin', 'admin@test.com');
   ```

---

### 2.4 — Edge Functions (Orquestación y Seguridad)

**Objetivo:** Implementar capa de lógica de negocio que invoca RPCs y maneja secretos.

1. **Estructura de carpetas:**
   ```
   supabase/functions/
   ├── create-tenant/
   │   ├── index.ts
   │   └── README.md
   ├── manage-superadmins/
   │   ├── index.ts
   │   └── README.md
   └── _shared/
       ├── supabase-client.ts
       └── auth-helpers.ts
   ```

2. **Crear Edge Function: `create-tenant`**
   ```bash
   supabase functions new create-tenant
   ```
   
   Archivo: `supabase/functions/create-tenant/index.ts`
   ```typescript
   import { serve } from 'https://deno.land/std@0.168.0/http/server.ts'
   import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'
   
   const corsHeaders = {
     'Access-Control-Allow-Origin': '*',
     'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
   }
   
   serve(async (req) => {
     if (req.method === 'OPTIONS') {
       return new Response('ok', { headers: corsHeaders })
     }
   
     try {
       // 1. Validar autenticación
       const authHeader = req.headers.get('Authorization')
       if (!authHeader) {
         throw new Error('Missing authorization header')
       }
   
       // 2. Crear cliente Supabase con service_role
       const supabaseAdmin = createClient(
         Deno.env.get('SUPABASE_URL') ?? '',
         Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? '',
       )
   
       // 3. Validar que el usuario es superadmin
       const token = authHeader.replace('Bearer ', '')
       const { data: { user }, error: authError } = await supabaseAdmin.auth.getUser(token)
       if (authError || !user) {
         throw new Error('Invalid token')
       }
   
       const { data: superadmin } = await supabaseAdmin
         .from('superadmins')
         .select('*')
         .eq('user_id', user.id)
         .single()
   
       if (!superadmin) {
         return new Response(JSON.stringify({ error: 'Not a superadmin' }), {
           status: 403,
           headers: { ...corsHeaders, 'Content-Type': 'application/json' },
         })
       }
   
       // 4. Parsear body
       const { tenant_id, name, plan, owner_email } = await req.json()
   
       // 5. Llamar a RPC create_store_tenant
       const { data, error } = await supabaseAdmin.rpc('create_store_tenant', {
         p_tenant_id: tenant_id,
         p_name: name,
         p_plan: plan || 'basic',
         p_owner_user_id: user.id,
         p_admin_email: owner_email,
       })
   
       if (error) {
         throw error
       }
   
       // 6. Responder
       return new Response(JSON.stringify({ success: true, data }), {
         headers: { ...corsHeaders, 'Content-Type': 'application/json' },
       })
     } catch (error) {
       return new Response(JSON.stringify({ error: error.message }), {
         status: 400,
         headers: { ...corsHeaders, 'Content-Type': 'application/json' },
       })
     }
   })
   ```

3. **Probar localmente:**
   ```bash
   supabase functions serve create-tenant
   
   # En otra terminal
   curl -X POST 'http://localhost:54321/functions/v1/create-tenant' \
     -H 'Authorization: Bearer <YOUR_SERVICE_ROLE_KEY>' \
     -H 'Content-Type: application/json' \
     -d '{"tenant_id": 2, "name": "Test Tenant", "plan": "pro", "owner_email": "owner@test.com"}'
   ```

4. **Deploy a remota:**
   ```bash
   supabase functions deploy create-tenant --project-ref <PROJECT_REF>
   ```

5. **Crear Edge Function: `manage-superadmins`**
   - Repetir proceso similar
   - Implementar endpoints: add, remove, list
   - Invocar RPC `add_superadmin`

---

### 2.5 — Pruebas Locales Completas

**Checklist de validación:**

- [ ] Todas las tablas creadas y con RLS
- [ ] Políticas deny-all aplicadas
- [ ] Funciones auxiliares (triggers) funcionando
- [ ] RPCs creadas y ejecutables con service_role
- [ ] Edge Functions desplegadas localmente
- [ ] Flujo end-to-end: crear tenant → verificar schema creado
- [ ] Flujo end-to-end: agregar superadmin → verificar en tabla
- [ ] No hay errores en logs de Supabase local
- [ ] Secrets no expuestos (usar `.env` local)

**Comandos de prueba:**
```bash
# Reset completo
supabase db reset --linked

# Aplicar todas las migraciones
supabase migration up

# Verificar schema
psql $DATABASE_URL -c "\dt public.*"

# Probar Edge Functions
supabase functions serve

# Ejecutar tests de integración (crear después en backend)
pytest backend/tests/integration/test_edge_functions.py
```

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

**Objetivo:** Convertir backend FastAPI en coordinador/router que delega lógica a Edge Functions, manteniendo solo middleware esencial y validaciones de seguridad.

### 3.1 — Refactor de Endpoints para Delegar a Edge Functions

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

**DESPUÉS (delega a Edge Function):**
```python
@router.post("/stores")
async def create_store(data: CreateStoreRequest, user = Depends(get_current_superadmin)):
    """Proxy to Edge Function create-tenant"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.SUPABASE_URL}/functions/v1/create-tenant",
            headers={
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                "Content-Type": "application/json"
            },
            json=data.dict(),
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()
```

**Endpoints a refactorizar (prioridad):**

1. **Super Admin:**
   - `POST /api/super-admin/stores` → `create-tenant` Edge Function
   - `POST /api/super-admin/superadmins` → `manage-superadmins` Edge Function
   - `PATCH /api/super-admin/stores/{id}/status` → `update-tenant-status` Edge Function

2. **Provisioning:**
   - `POST /api/provisioning/tenant` → Edge Function

3. **QR Management:**
   - `POST /api/qr/generate` → `qr-management` Edge Function
   - `POST /api/qr/validate` → Edge Function

**Pasos:**

1. **Crear cliente Edge Functions reutilizable:**
   
   Archivo: `backend/app/core/edge_client.py`
   ```python
   import httpx
   from typing import Any, Dict, Optional
   from backend.app.core.config import get_settings
   
   class EdgeFunctionClient:
       def __init__(self):
           self.settings = get_settings()
           self.base_url = f"{self.settings.SUPABASE_URL}/functions/v1"
           self.headers = {
               "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
               "Content-Type": "application/json"
           }
       
       async def call(
           self,
           function_name: str,
           payload: Dict[str, Any],
           timeout: float = 30.0,
           additional_headers: Optional[Dict[str, str]] = None
       ) -> Dict[str, Any]:
           """Call Edge Function and return response"""
           headers = self.headers.copy()
           if additional_headers:
               headers.update(additional_headers)
           
           async with httpx.AsyncClient() as client:
               response = await client.post(
                   f"{self.base_url}/{function_name}",
                   headers=headers,
                   json=payload,
                   timeout=timeout
               )
               response.raise_for_status()
               return response.json()
   
   edge_client = EdgeFunctionClient()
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
