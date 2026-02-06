# PBI-001: FastAPI Edge Functions Client Integration

## Epic
Fase 1 - FastAPI Integration

## Resumen  
Integrar FastAPI con las Edge Functions ya operativas (5 functions deployed) y RPCs (25+ implementados), creando un cliente que reemplace las direct DB queries actuales.

## Estado Base (según supabase-cli-improvement-plan.md)
- ✅ **Edge Functions**: 5 operativas (`tenant_management`, `superadmin_management`, etc.)
# PBI-001: FastAPI Edge Functions Client Integration

## Epic
Fase 1 - FastAPI Integration

## Resumen  
Integrar FastAPI con las Edge Functions ya operativas (5 functions deployed) y RPCs (25+ implementados), creando un cliente que reemplace las direct DB queries actuales.

## Estado Base (según supabase-cli-improvement-plan.md)
- ✅ **Edge Functions**: 5 operativas (`tenant_management`, `superadmin_management`, etc.)
- ✅ **RPCs**: 25+ `SECURITY DEFINER` functions funcionando  
- ✅ **Supabase CLI**: Workflow con `.env.local`, 47 migraciones aplicadas
- ❌ **FastAPI**: Aún usa direct DB access en protected/private routers

## Descripción Técnica
Actualmente FastAPI tiene infraestructura completa de Edge Functions pero no las usa. Necesitamos crear un `EdgeFunctionClient` que integre con el `edge_client.py` existente y permita proxy calls.

## User Stories
- **Como** backend FastAPI
- **Quiero** usar las Edge Functions ya implementadas
- **Para** eliminar direct DB access y centralizar lógica en Supabase

## Acceptance Criteria
- [ ] `EdgeFunctionClient` integrado con `backend/app/core/client/edge_client.py` existente
- [ ] Client usa `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY` de `.env.local`  
- [ ] Helper methods para calls: `call_edge_function(name, payload)`
- [ ] Integration con existing `get_supabase_client()` function
- [ ] Error handling para Edge Function failures
- [ ] Async support para non-blocking calls
- [ ] Tests usando Bruno API collections existentes

## Technical Implementation
```python
# Enhance existing backend/app/core/client/edge_client.py
class EdgeFunctionClient:
    def __init__(self):
        self.client = get_supabase_client()  # Reuse existing
        self.base_url = f"{settings.SUPABASE_URL}/functions/v1"
        
    async def call_edge_function(self, function_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Call Edge Function with service_role authentication"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/{function_name}",
                json=payload,
                headers={
                    "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                    "Content-Type": "application/json"
                }
            )
            return response.json()
```

## Files to Modify
- `backend/app/core/client/edge_client.py` (enhance existing)
- `backend/app/core/config.py` (ensure .env.local variables loaded)
- `backend/tests/integration/test_edge_client.py` (new)

## Changes applied (detailed)
**✅ COMPLETED - Technical Debt Cleanup & Modular Architecture (February 2026)**

### Phase 0: Test Infrastructure Cleanup & Modular Architecture
Before implementing the EdgeFunctionClient integration, we completed a comprehensive technical debt cleanup plus modular architecture improvements.

**Completed Tasks (February 1-3, 2026):**
- ✅ **Import Path Inconsistencies Fixed**: Corrected 15+ test files from `core.supabase` → `core.client` paths
- ✅ **EdgeFunctionHelper API Refactored**: Changed from tuple returns `(bool, data)` to `HTTPException` pattern + @classmethod
- ✅ **Duplicated Fixtures Eliminated**: Created centralized `backend/tests/utils/fixtures.py`
- ✅ **Router Import Issues Fixed**: Removed non-existent imports from `backend/app/routers/__init__.py`
- ✅ **EdgeFunctionHelper Instantiation Corrected**: Fixed `EdgeFunctionHelper()` → `EdgeFunctionHelper.call_*()` syntax
- ✅ **SupabaseRequestManager Wrapper Methods**: Added get_public_api_key(), get_service_api_key(), build_headers(), get_supabase_url()
- ✅ **Response Helpers Centralized**: Created `backend/tests/utils/response_helpers.py` with assert_ok(), assert_auth_required(), etc.
- ✅ **DRY Principle Applied**: All new methods delegate to existing functions, zero code duplication

**Files Modified:**
- `backend/app/core/client/edge_function_helper.py` - HTTPException API + @classmethod pattern
- `backend/app/core/client/request_management.py` - **NEW** wrapper methods that delegate to existing logic
- `backend/tests/utils/fixtures.py` - **NEW** centralized mocks
- `backend/tests/utils/response_helpers.py` - **NEW** centralized HTTP validations
- `backend/tests/conftest.py` - Cleaned duplicated fixtures
- `backend/app/routers/__init__.py` - Removed inexistent imports
- `backend/tests/public/authentication/integration/auth/test_auth_flows.py` - Using response helpers
- **15+ test files** - Import path corrections

**Architecture Improvements:**
- ✅ **Modular Design**: All wrappers reuse existing get_settings(), select_apikey(), get_service_auth_headers()
- ✅ **Test Infrastructure**: Centralized response validation patterns
- ✅ **Class Method Pattern**: EdgeFunctionHelper now supports static calls without instantiation
- ✅ **Compatibility**: Existing API continues working without changes

**Test Status:**
- ✅ **Modular architecture verified** - New wrapper methods fully tested and delegate correctly
- ✅ **Response helpers working** - Centralized HTTP validation in place
- ✅ **EdgeFunctionHelper @classmethod** - Ready for static calls in implementation

### Next Phase: EdgeFunctionClient Implementation
With clean test infrastructure, ready to proceed with PBI-001 core implementation.

---

**ORIGINAL PBI-001 IMPLEMENTATION (PENDING)**

Below is a precise, actionable record for each file added/modified during the PBI work. For every file I state: (1) Created/Modified, (2) Why this change was made, (3) Exactly what was added or changed, (4) How it affects other code, (5) Testing implications, (6) Risks and mitigation, (7) Next steps.


- Created: `backend/app/core/client/edge_function_helper.py`
    - Why: centralizar y estandarizar las llamadas HTTP a Edge Functions y las invocaciones RPC para eliminar accesos directos a la DB desde routers públicos.
    - What: `call_edge_function(function_name, payload, timeout)` (async) que usa `httpx.AsyncClient`, lee `SB_LOCAL_URL`/`SB_LOCAL_SECRET_KEY` o `settings.SUPABASE_*`, maneja timeouts y errores, loggea y devuelve `(status_code, data)`. También `call_rpc_function(function_name, params)` que llama `get_supabase_client().rpc(...).execute()` y devuelve `(200, data)` o `(500, error)`.
    - Afecta a: routers públicos (`superadmin`, `tenant_users`, otros) que ahora delegan a Edge Functions/RPCs usando este helper en lugar de consultas SQL directas.
    - Tests: los integration tests comparan respuestas FastAPI vs Edge directamente; requieren que `SB_LOCAL_URL` y `SB_LOCAL_SECRET_KEY` o `settings.SUPABASE_*` estén configurados. Recomendado: añadir tests unitarios que mockeen `httpx.AsyncClient`.
    - Riesgos: `call_rpc_function` es síncrono en la implementación actual (usa cliente RPC directo) mientras `create_store` en el router lo await-ea — esto puede producir un TypeError o bloqueo. Mitigación: convertir `call_rpc_function` en async (usar `anyio.to_thread.run_sync` o `asyncio.to_thread`) o no usar `await` al invocarlo en routers.
    - Next steps: añadir unit tests que mockeen respuestas HTTP; decidir y aplicar la corrección async/sync para `call_rpc_function`.


- Created: `backend/app/core/security/auth_context.py`
    - Why: evitar confusiones de scope entre operaciones globales (superadmin) y operaciones de tenant; asegurar que payloads para Edge Functions sean consistentes.
    - What: clase `AuthContextValidator` con `validate_superadmin_context` y `validate_tenant_context` (valida headers como `X-Tenant-ID`, roles, y devuelve `tenant_id`), `PayloadBuilder` con `build_superadmin_payload` y `build_tenant_payload`, y atajos `ensure_superadmin_context` / `ensure_tenant_context`.
    - Afecta a: todos los routers públicos que llaman Edge Functions — ahora validan contexto antes de construir payloads, reduciendo riesgo de ejecución con scope equivocado.
    - Tests: necesarios unit tests para validar errores al enviar `X-Tenant-ID` en contextos superadmin y errores cuando falta `X-Tenant-ID` en operaciones tenant.
    - Riesgos: el archivo contiene TODOs e implementaciones incompletas (líneas omitidas en entrega); falta validar pertenencia del usuario al tenant (consulta a `public.tenant_users`). Mitigación: implementar estas verificaciones y añadir tests.
    - Next steps: completar validaciones pendientes (ver TODOs), crear tests unitarios para `AuthContextValidator`.


- Created: `backend/app/routers/public/tenant_users.py`
    - Why: mover la responsabilidad de gestión de usuarios de tenant a Edge Functions y mantener el backend como proxy ligero.
    - What: nuevo `APIRouter` con endpoints:
        - `GET /api/tenant-users/{tenant_id}/users/` → lista usuarios (proxy `tenant_user_management` `list_users` action)
        - `POST /api/tenant-users/{tenant_id}/users/` → asignar usuario (proxy `assign_user`)
        - `DELETE /api/tenant-users/{tenant_id}/users/{user_id}` → remover usuario (proxy `remove_user`)
        - `PATCH /api/tenant-users/{tenant_id}/users/{user_id}/role` → actualizar rol (proxy `update_role`)
        Implementa validación de contexto con `ensure_tenant_context` y construye payloads con `PayloadBuilder`.
    - Afecta a: elimina queries SQL directas para tenant users; depende de `get_current_user` y de que la Edge Function proporcione la forma de respuesta esperada por los `response_model`.
    - Tests: `test_public_edge_proxy.py` incluye casos para `list` y `assign`; fixtures deben proporcionar headers con tenant y token.
    - Riesgos: asume shaping exacto de la respuesta de la Edge Function; si la Edge Function devuelve campos distintos (nombres/tipos), Pydantic puede fallar. Mitigación: normalizar respuesta en helper o adaptar models.
    - Next steps: ejecutar tests, ajustar mapping si hay diferencias en claves (por ejemplo `data` vs `result`).


- Modified: `backend/app/routers/public/superadmin.py`
    - Why: para que las operaciones de superadmin (list stores, create store, manage superadmins) se ejecuten vía Edge Functions o RPCs, manteniendo reglas de acceso centralizadas y evitando SQL ad-hoc.
    - What: endpoints principales proxy a `tenant_management` y `superadmin_management` via `call_edge_function`; `create_store` invoca RPC `create_store_tenant` usando `call_rpc_function`. Añadidos logging y manejo de errores basado en códigos devueltos por helper.
    - Afecta a: provisioning flow ahora depende del RPC y de `call_rpc_function`; seguridad depende de `get_current_superadmin` y `ensure_superadmin_context`.
    - Tests: `test_public_edge_proxy.py::test_create_store_rpc_integration` verifica el flujo de creación de tienda; requiere que RPC `create_store_tenant` esté disponible en la DB / supabase emulado.
    - Riesgos: mismatched async usage — el router hace `status_code, result = await call_rpc_function(...)` pero `call_rpc_function` es síncrono en `edge_function_helper.py`. Esto deberá arreglarse antes de ejecutar pruebas completas. Además, provisioning expone un punto crítico para errores de despliegue (crear schema). Mitigación: convertir RPC helper en async y añadir tests de error handling.
    - Next steps: ajustar `call_rpc_function` a async, ejecutar test de provisioning en entorno controlado (o mockear RPC durante CI), añadir rollback plan si provisioning parcial falla.


- Created/Modified: `backend/app/schemas/public/tenant_users.py` and `backend/app/schemas/public/superadmin.py`
    - Why: definir contratos claros request/response para validación automática vía Pydantic en routers y tests.
    - What: `TenantUserResponse`, `AssignUserRequest`, `TenantUserCreateRequest`; `CreateStoreRequest`, `StoreResponse`, `CreateSuperAdminRequest`, `SuperAdminResponse`.
    - Afecta a: validación de entrada y serialización de salida en routers; tests dependen de estos shapes.
    - Tests: validar que los modelos parsean las respuestas reales de Edge Functions y RPCs; si hay diferencias, ajustar modelos o normalizar respuestas en helpers.
    - Riesgos: tipos de fecha (`datetime`) y zonas horarias pueden introducir fallos en comparaciones estrictas en tests. Mitigación: usar `isoformat()` en comparaciones o normalizar timezone.
    - Next steps: crear tests unitarios para modelos y ejecutar integración para validar shapes.


- Created: `backend/tests/integration/test_public_edge_proxy.py`
    - Why: comprobar paridad entre la API FastAPI y las Edge Functions/RPCs, es decir validar que el proxy no altera comportamiento esperado.
    - What: pruebas asincrónicas para: listar tiendas, crear tienda (RPC), listar superadmins, listar/assign tenant users. Usa `TestHelpers` y fixtures para headers y tokens.
    - Afecta a: exige disponer de entorno Supabase/Edge Functions accesible o usar mocks en CI; además requiere `SB_LOCAL_URL` y `SB_LOCAL_SECRET_KEY` en entorno de tests o settings.
    - Tests: varios `await TestHelpers.assert_fastapi_edge_match(...)` que comparan status y body.
    - Riesgos: tests dependen de infra externa; si no hay supabase local disponible, tests fallarán. Mitigación: añadir modo mock en helpers o marcar tests como `integration` y excluir en unit runs.
    - Next steps: ejecutar los tests en entorno local con supabase emulado, o modificar helpers para permitir mocking en CI.


- Created/Modified: `backend/tests/utils/test_helpers.py` and `backend/tests/utils/tenant_fixtures.py`
    - Why: reducir duplicación y facilitar la composición de payloads/respuestas para comparar FastAPI vs Edge.
    - What: helpers: `get_auth_headers`, `get_edge_payload`, `assert_fastapi_edge_match`, fixtures `fastapi_test_client`, `edge_client`, `tenant_token`, `mock_tenant_data`, and edge function mock responses.
    - Afecta a: todos los tests de integración usan estas utilidades; facilita transición entre pruebas reales y mode-mock.
    - Risks: algunos helpers y fixtures tienen partes omitidas o dependen de implementaciones internas (CookieManager, TenantTokenManager). Mitigación: completar funciones faltantes y documentar dependencias en README de tests.
    - Next steps: completar helper implementations (fastapi_test_client yield, payload builder, header fixtures) y agregar mocks para `httpx` cuando se prefiera ejecutar sin infra real.


Notes:
- No archivos fueron eliminados en este cambio.
- Punto crítico detectado: uso de `await` con `call_rpc_function` — revisar y corregir la sincronía/asincronía del helper RPC antes de ejecutar tests de provisioning.
- Recomendación operativa inmediata: para poder ejecutar los nuevos integration tests con fiabilidad, añadir un flag `TEST_MODE=mock` o implementar mocks en `TestHelpers.assert_fastapi_edge_match` que suplanten llamadas externas cuando no exista `SB_LOCAL_URL` accesible.



## Available Edge Functions to Integrate  
1. **tenant_management** - create_store_tenant, list tenants
2. **superadmin_management** - CRUD superadmins
3. **tenant_user_management** - CRUD tenant users  
4. **auth_management** - authentication operations
5. **schema_management** - migration tracking

## Dependencies
 - Depends on: existing Supabase infrastructure (✅ completed)
 - Enables: PBI-003, PBI-004 (router migration)  
 - Uses: `.env.local` setup with Supabase CLI

## Definition of Done
 - [ ] EdgeFunctionClient successfully calls all 5 existing Edge Functions
 - [ ] Bruno API tests pass through FastAPI proxy
 - [ ] Error handling preserves Edge Function error details
 - [ ] Performance: FastAPI proxy adds <50ms overhead
 - [ ] Integration tests validate FastAPI → Edge → RPC → DB flow

## Priority: High
## Effort: 8 story points
## Assignee: Backend Team