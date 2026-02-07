# Revisión Intensiva — Cambios Sesión 2026-02-06/07

> Guía archivo-por-archivo para revisión de cada cambio aplicado.
> Para cada archivo: por qué existe, por qué se cambió/creó/deprecó,
> qué función cumple, y qué otros archivos cumplen funciones relacionadas.

---

## Índice

| # | Archivo | Estado | Categoría |
|---|---------|--------|-----------|
| 1 | `supabase/functions/auth-operations/index.ts` | **ACTUALIZADO** | Edge Function |
| 2 | `supabase/functions/billing-operations/index.ts` | **REESCRITO** | Edge Function |
| 3 | `supabase/functions/_shared/types_auth_operations.ts` | **NUEVO** | Tipos compartidos |
| 4 | `supabase/functions/_shared/types_billing_operations.ts` | **NUEVO** | Tipos compartidos |
| 5 | `supabase/functions/_shared/types.ts` | **ACTUALIZADO** | Barrel de tipos |
| 6 | `sql/schema_migration/001_billing_rpcs.sql` | **NUEVO** | SQL RPCs |
| 7 | `sql/schema_migration/002_billing_tables.sql` | **NUEVO** | SQL Migración |
| 8 | `sql/schema_migration/README.md` | **NUEVO** | Documentación |
| 9 | `backend/app/models/billing.py` | **DEPRECADO** | Modelo SQLAlchemy |
| 10 | `backend/app/models/inventory.py` | **DEPRECADO** | Modelo SQLAlchemy |
| 11 | `backend/app/models/tables.py` | **DEPRECADO** | Modelo SQLAlchemy |
| 12 | `backend/app/models/base.py` | **DEPRECADO** | Base SQLAlchemy |
| 13 | `backend/app/models/protected/inventory.py` | **DEPRECADO** | Modelo duplicado |
| 14 | `backend/app/database.py` | **DEPRECADO** | Infraestructura DB |
| 15 | `backend/tests/integration/billing/test_billing_edge_functions.py` | **NUEVO** | Tests integración |
| 16 | `backend/tests/integration/auth/test_auth_edge_functions.py` | **NUEVO** | Tests integración |
| 17 | `supabase_copy/DEPRECATED.md` | **NUEVO** | Aviso deprecación |
| 18 | `openmemory.md` | **ACTUALIZADO** | Contexto proyecto |
| 19 | `supabase/migrations/20260206000000_add_billing_tables.sql` | **NUEVO** | Migración Supabase CLI |
| 20 | `supabase/migrations/20260206000100_update_create_store_tenant_billing.sql` | **NUEVO** | Migración Supabase CLI |
| 21 | `supabase/functions/_shared/supabase-client.ts` | **REFERENCIA** | Shared client Deno |
| 22 | `backend/app/schemas/billing.py` | **NUEVO** | Schemas Pydantic |
| 23 | `backend/app/routers/public/auth.py` | **EXISTENTE** | Router auth FastAPI |
| 24 | `backend/app/core/client/edge_function_helper.py` | **NUEVO** | Cliente Edge Functions |
| 25 | `backend/tests/billing/test_billing_schemas.py` | **NUEVO** | Tests Pydantic |
| 26 | `backend/tests/billing/test_billing_models.py` | **DEPRECADO** | Tests SQLAlchemy |
| 27 | `backend/tests/integration/billing/test_billing_integration.py` | **NUEVO** | Tests integración |
| 28 | `backend/tests/_deprecated/test_auth_integration.py` | **DEPRECADO** | Tests auth movidos |
| 29 | `backend/tests/_deprecated/test_auth_unit.py` | **DEPRECADO** | Tests auth movidos |
| 30 | `docs/billing_api.md` | **NUEVO** | Documentación API |
| 31 | `docs/billing_integration_summary_feb_2026.md` | **NUEVO** | Resumen integración |
| 32 | `openmemory/memory_auth_billing_integration_2026-02-06.md` | **NUEVO** | Memoria sesión |

---

## 1. `supabase/functions/auth-operations/index.ts`

**Estado:** ACTUALIZADO (360 líneas)

### ¿Por qué existe?
Edge Function multi-acción para operaciones de autenticación avanzada en Supabase Auth.
El frontend y el backend FastAPI la invocan para verificar tokens, refrescar sesiones,
cambiar contraseñas y reenviar correos de verificación.

### ¿Por qué se actualizó?
Antes de esta sesión tenía 3 problemas:

1. **Import inconsistente:** Usaba `jsr:@supabase/supabase-js@2` cuando el resto del proyecto usa `esm.sh`.
2. **No usaba `_shared/supabase-client.ts`:** Cada handler creaba su propio `createClient()` inline,
   duplicando lógica (URL, keys) que ya existía centralizada.
3. **`verify_email` muerto:** Handler que retornaba 501 ("not implemented") sin utilidad.

### ¿Qué función cumple ahora?
5 acciones de autenticación:

| Acción | Descripción | Cliente usado |
|--------|-------------|---------------|
| `verify_token` | Valida un access_token JWT | `supabaseAdmin` (service_role) de `_shared/` |
| `refresh_token` | Renueva tokens con refresh_token | `getAnonClient()` (anon key) |
| `change_password` | Cambia contraseña de usuario autenticado | `getServiceClientWithUserToken(token)` |
| `reset_password` | Envía email de reset de contraseña | `getAnonClient()` |
| `resend_verification` | Reenvía email de verificación | `getAnonClient()` |

### Archivos relacionados que cumplen funciones complementarias

| Archivo | Relación |
|---------|----------|
| `supabase/functions/_shared/supabase-client.ts` | Provee `supabaseAdmin` y `getSupabaseUrl()` que este archivo importa |
| `supabase/functions/_shared/types_auth_operations.ts` | Define `AuthOperationPayload`, `AuthOperationResult` que este archivo importa |
| `supabase/functions/_shared/types.ts` | Barrel que re-exporta tipos + helpers (`jsonResponse`, `errorResponse`) |
| `backend/app/routers/public/auth.py` | Router FastAPI que maneja login/logout/registro (complementario, NO duplicado) |
| `backend/app/core/client/edge_function_helper.py` | Cliente Python que llama a esta Edge Function desde FastAPI |

### Puntos clave para revisión
- [ ] Verificar que `getAnonClient()` usa `SUPABASE_ANON_KEY` (no service_role) para refresh/reset/resend
- [ ] Verificar que `supabaseAdmin` se importa de `_shared/` y no se crea inline
- [ ] Confirmar que `verify_email` fue eliminado del switch
- [ ] Validar que el import es `https://esm.sh/@supabase/supabase-js@2` (no `jsr:`)

---

## 2. `supabase/functions/billing-operations/index.ts`

**Estado:** REESCRITO COMPLETAMENTE (396 líneas)

### ¿Por qué existe?
Edge Function multi-acción para facturación electrónica colombiana (DIAN) vía Factus API.
Gestiona facturas, notas crédito, resoluciones de numeración y configuración de billing por tenant.

### ¿Por qué se reescribió?
La versión anterior tenía 4 problemas críticos:

1. **`supabase.from(\`${tenantSchema}.invoices\`)` NO funciona con PostgREST.**
   PostgREST no soporta nombres de tabla schema-calificados en `.from()`.
   Este patrón nunca habría funcionado en producción.
2. **5 de 9 handlers eran placeholders** que retornaban `success: false` sin lógica.
3. **Creaba su propio `createClient()` inline** en vez de usar `_shared/supabase-client.ts`.
4. **No seguía el patrón de RPCs** que usan las otras 4 Edge Functions del proyecto.

### ¿Qué función cumple ahora?
9 acciones de billing, TODAS vía `callRpc()`:

| Acción | RPC que invoca | Descripción |
|--------|---------------|-------------|
| `create_invoice` | `billing_create_invoice` | Crea factura con items, calcula totales, genera número |
| `list_invoices` | `billing_list_invoices` | Lista facturas con paginación y filtro por estado |
| `get_invoice` | `billing_get_invoice` | Obtiene factura por ID |
| `validate_invoice` | `billing_validate_invoice` | Marca factura como validada |
| `create_credit_note` | `billing_create_credit_note` | Crea nota crédito asociada a factura |
| `sync_ranges` | `billing_sync_ranges` | Sincroniza resoluciones DIAN |
| `list_ranges` | `billing_list_ranges` | Lista resoluciones de numeración |
| `get_config` | `billing_get_config` | Obtiene config de facturación del tenant |
| `update_config` | `billing_update_config` | Crea/actualiza config de facturación |

### Archivos relacionados que cumplen funciones complementarias

| Archivo | Relación |
|---------|----------|
| `supabase/functions/_shared/supabase-client.ts` | Provee `callRpc()` que es el ÚNICO mecanismo de acceso a BD |
| `supabase/functions/_shared/types_billing_operations.ts` | Define tipos `BillingOperationPayload`, `BillingOperationResult`, etc. |
| `sql/schema_migration/001_billing_rpcs.sql` | **DEPENDENCIA CRÍTICA:** Los 9 RPCs que esta función invoca. Sin este SQL aplicado, NADA funciona. |
| `sql/schema_migration/002_billing_tables.sql` | Crea las tablas (`invoices`, `billing_config`, `billing_resolutions`) que los RPCs consultan |
| `backend/app/schemas/billing.py` | Schemas Pydantic para validación en FastAPI (complementario, NO duplicado) |
| `backend/app/core/client/edge_function_helper.py` | Cliente Python que llama a esta Edge Function desde FastAPI |
| `backend/tests/integration/billing/test_billing_edge_functions.py` | Tests de integración para las 9 acciones |

### Puntos clave para revisión
- [ ] Ya no existe ningún `createClient()` — solo `callRpc()` de `_shared/`
- [ ] Ya no existe `.from()` — todo va por RPCs
- [ ] Cada handler valida inputs antes de llamar al RPC
- [ ] `tenant_schema` se calcula como `tenant_${padStart(tenant_id, 6, '0')}`
- [ ] TODO: La integración real con Factus API aún no existe (sync_ranges, validate_invoice registran en BD pero no llaman API externa)

---

## 3. `supabase/functions/_shared/types_auth_operations.ts`

**Estado:** NUEVO (41 líneas)

### ¿Por qué existe?
Sigue el patrón del proyecto: cada Edge Function tiene su archivo de tipos en `_shared/`.
Existían `types_tenant_management.ts`, `types_superadmin_management.ts`, etc., pero NO había
uno para auth-operations. Los tipos estaban inline en `auth-operations/index.ts`.

### ¿Qué función cumple?
Define las interfaces TypeScript para auth-operations:
- `AuthAction` — union type de las 5 acciones válidas
- `AuthOperationPayload` — estructura del body del request
- `AuthOperationResult` — estructura estándar de respuesta

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `supabase/functions/_shared/types.ts` | Lo re-exporta como `export * from "./types_auth_operations.ts"` |
| `supabase/functions/auth-operations/index.ts` | Lo importa vía `../\_shared/types.ts` |
| `supabase/functions/_shared/types_tenant_management.ts` | Patrón idéntico para tenant management (referencia de diseño) |

### Puntos clave para revisión
- [ ] `AuthAction` incluye exactamente 5 acciones (NO `verify_email`)
- [ ] Los tipos coinciden con lo que `auth-operations/index.ts` espera

---

## 4. `supabase/functions/_shared/types_billing_operations.ts`

**Estado:** NUEVO (71 líneas)

### ¿Por qué existe?
Mismo patrón que #3. Los tipos de billing estaban inline en `billing-operations/index.ts`.
Al extraerlos, se pueden reutilizar desde otros archivos si es necesario.

### ¿Qué función cumple?
Define interfaces para billing-operations:
- `BillingAction` — union type de 9 acciones
- `BillingOperationPayload` — body del request (action + tenant_id + data)
- `BillingOperationResult` — respuesta estándar (success, message, data, errors)
- `CreateInvoiceData` — estructura de datos para crear factura
- `InvoiceItem` — item individual de factura
- `BillingConfigData` — estructura de configuración

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `supabase/functions/_shared/types.ts` | Lo re-exporta |
| `supabase/functions/billing-operations/index.ts` | Lo importa vía barrel |
| `backend/app/schemas/billing.py` | Schemas Pydantic equivalentes para validación Python (NO duplicado — diferentes lenguajes/contextos) |

### Puntos clave para revisión
- [ ] `BillingAction` incluye exactamente 9 acciones
- [ ] `CreateInvoiceData` tiene los campos que `billing_create_invoice` RPC espera
- [ ] `InvoiceItem` tiene `description`, `quantity`, `unit_price`, `tax_rate?`

---

## 5. `supabase/functions/_shared/types.ts`

**Estado:** ACTUALIZADO (63 líneas)

### ¿Por qué existe?
Barrel file (punto de entrada único) para TODOS los tipos de Edge Functions.
Permite que cada Edge Function haga `import { ... } from "../_shared/types.ts"` sin
importar de archivos individuales.

### ¿Por qué se actualizó?
Se añadieron 2 líneas de re-export:
```typescript
export * from "./types_auth_operations.ts";
export * from "./types_billing_operations.ts";
```

### ¿Qué función cumple?
Re-exporta tipos de 6 módulos + define 3 helpers de respuesta:
- `jsonResponse(body, status)` — respuesta JSON estándar
- `errorResponse(error, message, status)` — respuesta de error
- `structuredErrorResponse(code, hint, status)` — error con código y hint

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| Todos los `types_*.ts` en `_shared/` | Son los módulos que re-exporta |
| Toda Edge Function | Importa de este archivo |

### Puntos clave para revisión
- [ ] Tiene 6 re-exports: tenant, superadmin, tenant_user, schema, auth, billing
- [ ] Los helpers `jsonResponse`, `errorResponse`, `structuredErrorResponse` siguen existiendo

---

## 6. `sql/schema_migration/001_billing_rpcs.sql`

**Estado:** NUEVO (607 líneas)

### ¿Por qué existe?
Las 9 acciones de `billing-operations` Edge Function necesitan RPCs en PostgreSQL.
Antes NO existían — billing-operations intentaba usar `.from()` directamente.
El patrón del proyecto es: **Edge Function → callRpc() → SECURITY DEFINER function → tenant schema**.

### ¿Qué función cumple?
Define 9 funciones PostgreSQL en `public` schema:

| RPC | Parámetros clave | Qué hace |
|-----|-------------------|----------|
| `billing_get_config(schema, tenant_id)` | schema_name, tenant_id | Lee billing_config del tenant |
| `billing_update_config(schema, tenant_id, ...)` | +nit, factus_email, factus_client_id, factus_client_secret, billing_active | Upsert de config |
| `billing_list_invoices(schema, tenant_id, ...)` | +limit, offset, status | Lista facturas con paginación |
| `billing_get_invoice(schema, tenant_id, invoice_id)` | invoice_id | Lee una factura |
| `billing_create_invoice(schema, tenant_id, ...)` | +resolution_id, customer_*, items JSON, notes | Crea factura, calcula totales, incrementa numeración |
| `billing_validate_invoice(schema, tenant_id, invoice_id)` | invoice_id | Cambia dian_status a 'validated' |
| `billing_create_credit_note(schema, tenant_id, ...)` | +invoice_id, reason, items (opt) | Crea nota crédito vinculada a factura |
| `billing_list_ranges(schema, tenant_id)` | — | Lista resoluciones de numeración |
| `billing_sync_ranges(schema, tenant_id, ranges_json)` | ranges JSON | Upsert de resoluciones DIAN |

**Seguridad:** Todos son `SECURITY DEFINER`, `SET search_path = public`, con REVOKE/GRANT solo a `service_role`.

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `supabase/functions/billing-operations/index.ts` | **CONSUMIDOR:** Llama estos RPCs vía `callRpc("billing_*", {...})` |
| `supabase/functions/_shared/supabase-client.ts` | `callRpc()` usa `fetch()` contra `/rest/v1/rpc/{name}` con service_role |
| `sql/schema_migration/002_billing_tables.sql` | **DEPENDENCIA:** Estos RPCs operan sobre tablas que 002 crea |
| `sql/rcps/create_store_tenant.sql` | Patrón similar (SECURITY DEFINER + schema-aware) — referencia de diseño |
| `sql/rcps/get_tenants.sql` | Otro RPC del mismo patrón — referencia |

### Puntos clave para revisión
- [ ] Cada función valida `p_schema_name` y `p_tenant_id`
- [ ] `billing_create_invoice` verifica resolución activa y rango no agotado
- [ ] `billing_create_invoice` incrementa `current_number` en la resolución
- [ ] `billing_create_credit_note` vincula a factura existente con `related_invoice_id`
- [ ] `billing_sync_ranges` usa `ON CONFLICT (tenant_id, resolution_number) DO UPDATE`
- [ ] Todos tienen REVOKE PUBLIC + GRANT service_role

---

## 7. `sql/schema_migration/002_billing_tables.sql`

**Estado:** NUEVO (114 líneas)

### ¿Por qué existe?
Las tablas de billing (`billing_config`, `billing_resolutions`, `invoices`) NO estaban en `tenant_schema_template.sql`.
El template base crea 8 tablas operativas (mesas, ordenes, productos, etc.) pero billing es un módulo separado
que se aplica adicionalmente.

### ¿Qué función cumple?
Define `apply_tenant_billing_tables(p_schema_name)` que crea 3 tablas:

| Tabla | Propósito | Columnas clave |
|-------|-----------|----------------|
| `billing_config` | Configuración Factus por tenant | nit, factus_email, factus_client_id, factus_client_secret, billing_active |
| `billing_resolutions` | Resoluciones DIAN (rangos autorizados) | resolution_number, prefix, range_start/end, current_number, valid_from/until, is_active |
| `invoices` | Facturas electrónicas + notas crédito | invoice_number, invoice_type, customer_*, items (JSONB), subtotal/tax/total, dian_status, dian_cufe |

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `sql/templates/tenant_schema_template.sql` | `apply_tenant_template()` — crea las tablas BASE. Este archivo crea tablas ADICIONALES de billing. |
| `sql/schema_migration/001_billing_rpcs.sql` | Los RPCs que operan sobre estas tablas |
| `sql/rcps/create_store_tenant.sql` | Llama a `apply_tenant_template()`. En el futuro debería llamar también a `apply_tenant_billing_tables()` si se habilita billing |

### ¿Cómo se aplica?
```sql
-- Para un tenant existente:
SELECT public.apply_tenant_billing_tables('tenant_000001');
```

### Puntos clave para revisión
- [ ] Todas las tablas usan `IF NOT EXISTS` (idempotente)
- [ ] `billing_resolutions` tiene constraint `UNIQUE (tenant_id, resolution_number)` — necesario para sync_ranges upsert
- [ ] `invoices` tiene FK a `billing_resolutions(id)` y self-reference para `related_invoice_id`
- [ ] Índices: por tenant_id, invoice_number, dian_status, created_at DESC
- [ ] `factus_client_secret` se almacena en texto — considerar vault/encryption en producción

---

## 8. `sql/schema_migration/README.md`

**Estado:** NUEVO (41 líneas)

### ¿Por qué existe?
Documenta la nueva carpeta `sql/schema_migration/` con convenciones de nombrado y orden de aplicación.

### Puntos clave para revisión
- [ ] Orden correcto: 002 (tablas) antes que 001 (RPCs)
- [ ] Ejemplo de aplicación a tenant existente

---

## 9. `backend/app/models/billing.py`

**Estado:** DEPRECADO (367 líneas)

### ¿Por qué se deprecó?
Define modelos SQLAlchemy (`Invoice`, `BillingResolution`, `BillingConfig`) que mapean tablas de billing.
Esto viola la arquitectura porque:
- Las tablas de billing viven en tenant schemas (`tenant_000001.invoices`)
- SQLAlchemy no puede manejar schema-switching dinámico de forma limpia
- El acceso a BD se hace exclusivamente via Edge Functions → RPCs

### ¿Qué función cumplía?
Definía las clases ORM para billing. Ya no se necesita.

### ¿Quién cumple esa función ahora?

| Función anterior | Reemplazo actual |
|-----------------|-----------------|
| Definición de tablas | `sql/schema_migration/002_billing_tables.sql` (`apply_tenant_billing_tables()`) |
| Lectura/escritura de datos | `sql/schema_migration/001_billing_rpcs.sql` (9 RPCs) |
| Validación de datos (Python) | `backend/app/schemas/billing.py` (Pydantic schemas, sigue activo) |
| Invocación desde FastAPI | `backend/app/core/client/edge_function_helper.py` + `billing-operations` Edge Function |

### Puntos clave para revisión
- [ ] Tiene comentario `DEPRECATED` al inicio del archivo
- [ ] NO eliminarlo aún — puede haber imports residuales que necesiten limpieza
- [ ] `backend/app/schemas/billing.py` (Pydantic) sigue activo y NO está deprecado

---

## 10. `backend/app/models/inventory.py`

**Estado:** DEPRECADO (233 líneas)

### ¿Por qué se deprecó?
Modelos SQLAlchemy para insumos/inventario. Misma razón que #9: las tablas (`insumos`, `productos`, `recetas`) viven en tenant schemas y se acceden vía Edge Functions.

### ¿Quién cumple esa función ahora?

| Función anterior | Reemplazo actual |
|-----------------|-----------------|
| Definición de tablas | `sql/templates/tenant_schema_template.sql` (ya incluye insumos, productos, recetas) |
| CRUD | `supabase_copy/functions/ingredient_management/` (staging, RPCs pendientes) |

### Puntos clave para revisión
- [ ] Las tablas ya existen en `tenant_schema_template.sql`
- [ ] Los RPCs de inventario (get/create/update/delete_tenant_ingredient) NO existen aún en `sql/rcps/`
- [ ] La Edge Function `ingredient_management` existe solo en `supabase_copy/` (staging)

---

## 11. `backend/app/models/tables.py`

**Estado:** DEPRECADO (68 líneas)

### ¿Por qué se deprecó?
Modelo SQLAlchemy para `mesas`. La tabla ya está en `tenant_schema_template.sql`.

### ¿Quién cumple esa función ahora?
- Tabla: `tenant_schema_template.sql` (tabla `mesas`)
- CRUD: `supabase_copy/functions/table_management/` (staging)
- RPCs: NO existen aún

---

## 12. `backend/app/models/base.py`

**Estado:** DEPRECADO (23 líneas)

### ¿Por qué se deprecó?
Definía `Base = declarative_base()` de SQLAlchemy. Sin modelos ORM, no hay Base.

### ¿Quién cumple esa función ahora?
Nadie — no se necesita. El backend no tiene conexión directa a BD.

---

## 13. `backend/app/models/protected/inventory.py`

**Estado:** DEPRECADO (189 líneas)

### ¿Por qué se deprecó?
Duplicado de `backend/app/models/inventory.py` en subcarpeta `protected/`. Doble violación: SQLAlchemy + DRY.

---

## 14. `backend/app/database.py`

**Estado:** DEPRECADO (158 líneas)

### ¿Por qué se deprecó?
Contenía toda la infraestructura de SQLAlchemy: engine, `SessionLocal`, `get_db()` dependency.
Con la arquitectura de Edge Functions, el backend Python NO abre conexiones directas a PostgreSQL.

### ¿Quién cumple esa función ahora?

| Función anterior | Reemplazo actual |
|-----------------|-----------------|
| `get_db()` (sesión DB) | `EdgeFunctionHelper.call_edge_function()` (HTTP, no DB) |
| `engine` (conexión PG) | Supabase client en Edge Functions (`_shared/supabase-client.ts`) |
| `SessionLocal` | No aplica — no hay ORM |

### Puntos clave para revisión
- [ ] Si hay routers que aún usan `Depends(get_db)`, necesitan migración
- [ ] El archivo existe pero no debe importarse en código nuevo

---

## 15. `backend/tests/integration/billing/test_billing_edge_functions.py`

**Estado:** NUEVO (321 líneas)

### ¿Por qué existe?
Reemplaza tests de modelos SQLAlchemy deprecados. Testea las 9 acciones de `billing-operations`
Edge Function usando `EdgeFunctionHelper` para hacer llamadas HTTP reales.

### ¿Qué función cumple?
Tests de integración para:
- `get_config` / `update_config` — CRUD de configuración billing
- `list_ranges` / `sync_ranges` — gestión de resoluciones DIAN
- `create_invoice` / `list_invoices` / `get_invoice` — flujo de facturación
- `validate_invoice` / `create_credit_note` — operaciones post-factura
- Aislamiento de tenant schemas

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `backend/app/core/client/edge_function_helper.py` | Clase que los tests usan para llamar Edge Functions |
| `supabase/functions/billing-operations/index.ts` | La Edge Function que se testea |
| `backend/tests/conftest.py` | Fixtures compartidos |

---

## 16. `backend/tests/integration/auth/test_auth_edge_functions.py`

**Estado:** NUEVO (293 líneas)

### ¿Por qué existe?
Tests de integración para `auth-operations` Edge Function. Verifica que las 5 acciones
funcionan correctamente via HTTP.

### ¿Qué función cumple?
Tests para: verify_token, refresh_token, change_password, reset_password, resend_verification.
Incluye tests de error (token inválido, parámetros faltantes, etc.).

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `supabase/functions/auth-operations/index.ts` | La Edge Function que se testea |
| `backend/app/routers/public/auth.py` | Router de auth existente (complementario, testea login/logout) |

---

## 17. `supabase_copy/DEPRECATED.md`

**Estado:** NUEVO (49 líneas)

### ¿Por qué existe?
Aviso de que toda la carpeta `supabase_copy/` es staging/deprecated. Contiene:
- 4 Edge Functions en staging (`ingredient_management`, `order_management`, `product_management`, `table_management`)
- Backend de facturación antiguo con SQLModel
- Migraciones legacy

### Puntos clave para revisión
- [ ] Las 4 Edge Functions de staging usan `Deno.serve()` de `std@0.168.0` (deprecated)
- [ ] Sus RPCs NO existen en `sql/rcps/`
- [ ] NO eliminar aún — sirven como referencia para cuando se creen los RPCs de POS

---

## 18. `openmemory.md`

**Estado:** ACTUALIZADO

### ¿Por qué se actualizó?
Refleja el estado actual del proyecto post-refactor:
- Overview corregido: "FastAPI + Pydantic v2" (sin mención a SQLAlchemy)
- Nota explícita: "CRUD via Edge Functions + RPCs — NO SQLAlchemy models"
- Nuevas secciones: Architecture Correction, Edge Functions Update, SQL Migrations, Edge Functions Map

---

## 19. `supabase/migrations/20260206000000_add_billing_tables.sql`

**Estado:** NUEVO (220 líneas)

### ¿Por qué existe?
Migración **Supabase CLI** (diferente de `sql/schema_migration/` que son scripts manuales).
El CLI de Supabase ejecuta estas migraciones automáticamente al hacer `supabase db push` o `supabase db reset`.
Define `apply_tenant_billing_tables(p_schema_name)` — la misma función que `sql/schema_migration/002_billing_tables.sql`
pero empaquetada como migración formal con timestamp para que Supabase la rastree.

### ¿Qué función cumple?
Crea 3 tablas de billing en cualquier tenant schema:

| Tabla | Propósito |
|-------|-----------|
| `billing_resolutions` | Resoluciones DIAN (rangos de numeración autorizados) |
| `billing_config` | Configuración Factus por tenant (NIT, credenciales, estado) |
| `invoices` | Facturas electrónicas + notas crédito |

Incluye índices, constraints, FK al `billing_resolutions`, y self-reference para `related_invoice_id`.

### Diferencia con `sql/schema_migration/002_billing_tables.sql`
Ambos definen la misma función `apply_tenant_billing_tables()`. La versión en `supabase/migrations/` es la que
se aplica automáticamente en deploy. La de `sql/schema_migration/` es para aplicación manual o documentación.

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `sql/schema_migration/002_billing_tables.sql` | Versión manual de la misma función |
| `sql/schema_migration/001_billing_rpcs.sql` | RPCs que operan sobre estas tablas |
| `supabase/migrations/20260206000100_update_create_store_tenant_billing.sql` | Integra billing en provisioning |
| `sql/templates/tenant_schema_template.sql` | Template BASE (8 tablas operativas, sin billing) |

### Puntos clave para revisión
- [ ] `IF NOT EXISTS` en todas las tablas (idempotente)
- [ ] `billing_resolutions` tiene `UNIQUE (tenant_id, resolution_number)` para upsert
- [ ] `invoices` tiene FK a `billing_resolutions(id)` y self-FK para `related_invoice_id`
- [ ] Verificar que no hay conflicto con `sql/schema_migration/002_billing_tables.sql` (misma función, doble definición)

---

## 20. `supabase/migrations/20260206000100_update_create_store_tenant_billing.sql`

**Estado:** NUEVO (98 líneas)

### ¿Por qué existe?
Actualiza la función `create_store_tenant()` para que automáticamente llame a
`apply_tenant_billing_tables()` al crear un nuevo tenant. Sin esta migración,
los tenants nuevos se crearían SIN tablas de billing.

### ¿Qué función cumple?
Redefine `public.create_store_tenant(p_tenant_id, p_name, p_plan, ...)` añadiendo al final:
```sql
PERFORM apply_tenant_billing_tables(v_schema_name);
```
De esta forma, todo tenant nuevo obtiene tablas de billing automáticamente.

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `sql/rcps/create_store_tenant.sql` | Versión anterior de la misma función (sin billing) |
| `supabase/migrations/20260206000000_add_billing_tables.sql` | Define `apply_tenant_billing_tables()` que esta migración invoca |
| `supabase/functions/superadmin_management/index.ts` | Edge Function que llama `create_store_tenant` RPC |

### Puntos clave para revisión
- [ ] La firma coincide con la versión actual en `sql/rcps/create_store_tenant.sql`
- [ ] El `PERFORM apply_tenant_billing_tables(v_schema_name)` está después de `apply_tenant_template()`
- [ ] No rompe tenants existentes (solo afecta creación de nuevos)

---

## 21. `supabase/functions/_shared/supabase-client.ts`

**Estado:** REFERENCIA — no se modificó en esta sesión, pero es DEPENDENCIA CRÍTICA de todo lo cambiado (89 líneas)

### ¿Por qué se incluye en esta revisión?
Todos los cambios de esta sesión dependen de este archivo:
- `auth-operations` ahora importa `supabaseAdmin` de aquí (antes creaba su propio client)
- `billing-operations` usa `callRpc()` de aquí para TODAS las operaciones

### ¿Qué función cumple?
Centraliza la conexión Supabase con `service_role` para Edge Functions:

| Export | Función |
|--------|---------|
| `supabaseAdmin` | Cliente Supabase con service_role (operaciones privilegiadas) |
| `getSupabaseUrl()` | URL base de Supabase |
| `getServiceRoleKey()` | Service role key |
| `callRpc<T>(rpcName, payload)` | Helper que llama RPCs via PostgREST usando `fetch()` + service_role auth |

### Variables de entorno que consume
- `SUPABASE_URL` / `SB_LOCAL_URL` (fallback para dev local)
- `SUPABASE_SERVICE_ROLE_KEY` / `SB_LOCAL_SECRET_KEY` (fallback para dev local)

### Archivos que dependen de este

| Archivo | Qué importa |
|---------|-------------|
| `auth-operations/index.ts` | `supabaseAdmin`, `getSupabaseUrl()`, `getServiceRoleKey()` |
| `billing-operations/index.ts` | `callRpc` |
| `schema_management/index.ts` | `callRpc`, `supabaseAdmin` |
| `superadmin_management/index.ts` | `callRpc`, `supabaseAdmin` |
| `tenant_management/index.ts` | `callRpc`, `supabaseAdmin` |
| `tenant_user_management/index.ts` | `callRpc`, `supabaseAdmin` |

### Puntos clave para revisión
- [ ] Usa `esm.sh/@supabase/supabase-js@2` (no `jsr:`)
- [ ] Fallback `SB_LOCAL_URL` / `SB_LOCAL_SECRET_KEY` para desarrollo local
- [ ] `callRpc()` añade headers `apikey` y `Authorization: Bearer` con service_role
- [ ] `callRpc()` usa `Prefer: return=representation` para obtener datos de vuelta

---

## 22. `backend/app/schemas/billing.py`

**Estado:** NUEVO (305 líneas) — ACTIVO, NO deprecado

### ¿Por qué existe?
Los modelos SQLAlchemy de billing (`backend/app/models/billing.py`) fueron deprecados, pero los schemas
Pydantic siguen siendo necesarios. FastAPI los usa para:
- Validar requests del frontend antes de llamar Edge Functions
- Tipificar responses para Swagger/OpenAPI documentation
- Serializar datos que vuelven de Edge Functions

### ¿Qué función cumple?
Schemas Pydantic v2 para facturación DIAN:

| Schema | Propósito |
|--------|-----------|
| `BillingResolutionCreate/Update/Resp` | CRUD de resoluciones DIAN |
| `InvoiceItemCreate` | Item individual de factura |
| `InvoiceCustomer` | Datos del cliente en factura |
| `InvoiceCreate/Update/Resp` | CRUD de facturas |
| `BillingConfigCreate/Update/Resp` | Configuración de facturación por tenant |

### ¿Cómo se diferencia de los tipos Deno?

| Archivo | Lenguaje | Lugar de uso |
|---------|----------|-------------|
| `_shared/types_billing_operations.ts` | TypeScript | Edge Function (validación en Deno) |
| `backend/app/schemas/billing.py` | Python | FastAPI routers (validación en Python) |

Ambos validan los mismos datos pero en contextos diferentes. NO son duplicados.

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `backend/app/models/billing.py` | DEPRECADO — este archivo lo REEMPLAZA para validación |
| `supabase/functions/_shared/types_billing_operations.ts` | Equivalente TypeScript |
| `backend/tests/billing/test_billing_schemas.py` | Tests que validan estos schemas |

### Puntos clave para revisión
- [ ] Usa Pydantic v2 (`BaseModel`, `ConfigDict`, `model_config`)
- [ ] Los campos coinciden con lo que los RPCs esperan/devuelven
- [ ] `InvoiceItemCreate` valida `quantity > 0`, `unit_price >= 0`

---

## 23. `backend/app/routers/public/auth.py`

**Estado:** EXISTENTE (281 líneas) — no se reescribió, pero es complementario a `auth-operations`

### ¿Por qué se incluye en esta revisión?
Este router y la Edge Function `auth-operations` son los dos puntos de autenticación del sistema.
Al refactorizar `auth-operations`, hay que verificar que NO hay duplicación ni conflicto con este router.

### ¿Qué función cumple?
Router FastAPI para autenticación con Supabase Auth usando cookies HttpOnly:

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/api/v1/auth/login` | POST | Login con email/password, setea cookies HttpOnly |
| `/api/v1/auth/logout` | POST | Logout, elimina cookies |
| `/api/v1/auth/register` | POST | Registro de nuevo usuario |
| `/api/v1/auth/refresh` | POST | Refresh de tokens usando cookie |

### División de responsabilidades con `auth-operations`

| Operación | Quién la maneja | Por qué |
|-----------|----------------|---------|
| Login/logout/register | `auth.py` router | Necesita setear cookies HttpOnly (no posible desde Edge Function) |
| verify_token | `auth-operations` | Validación de JWT sin estado de cookies |
| refresh_token | `auth-operations` | Alternativa a refresh via cookies (para clientes sin cookies) |
| change/reset password | `auth-operations` | No requiere cookies |

### Puntos clave para revisión
- [ ] NO duplica funcionalidad de `auth-operations` — complementario
- [ ] Usa `get_supabase_client()` de `edge_client.py` (no crea su propio client)
- [ ] Cookies tienen `httponly=True`, `secure=True`, `samesite="lax"`

---

## 24. `backend/app/core/client/edge_function_helper.py`

**Estado:** NUEVO (178 líneas) — infraestructura clave

### ¿Por qué existe?
Es el puente entre FastAPI y las Edge Functions de Supabase. Sin este archivo,
el backend Python no podría invocar Edge Functions.

### ¿Qué función cumple?
Clase `EdgeFunctionHelper` con métodos estáticos:

| Método | Descripción |
|--------|-------------|
| `call_edge_function(func_name, payload, timeout)` | Llamada HTTP POST a Edge Function con service_role auth |
| `call_rpc_function(rpc_name, params)` | Llamada directa a RPC vía PostgREST (sin pasar por Edge Function) |

### Archivos que dependen de este

| Archivo | Contexto |
|---------|----------|
| `backend/tests/integration/billing/test_billing_edge_functions.py` | Tests de billing usan esta clase |
| `backend/tests/integration/auth/test_auth_edge_functions.py` | Tests de auth usan esta clase |
| `backend/tests/integration/billing/test_billing_integration.py` | Tests de integración billing |
| Cualquier router FastAPI que llame Edge Functions | Punto de entrada centralizado |

### Archivos de los que depende

| Archivo | Qué importa |
|---------|-------------|
| `backend/app/core/client/edge_client.py` | `get_supabase_client()` |
| `backend/app/core/client/request_management.py` | `get_service_auth_headers()` |
| `backend/app/core/config.py` | `get_settings()` (URL de Supabase) |

### Puntos clave para revisión
- [ ] Usa `httpx` async para llamadas HTTP
- [ ] Timeout configurable
- [ ] Maneja errores HTTP y los convierte a `HTTPException`
- [ ] Headers incluyen `Authorization: Bearer {service_role_key}`

---

## 25. `backend/tests/billing/test_billing_schemas.py`

**Estado:** NUEVO (413 líneas)

### ¿Por qué existe?
Tests unitarios para los schemas Pydantic de billing. Validan que los schemas
aceptan datos válidos y rechazan datos inválidos SIN tocar red ni BD.

### ¿Qué función cumple?
Tests de validación Pydantic para:
- `BillingResolutionCreate/Update/Resp` — resoluciones DIAN
- `InvoiceItemCreate` — items de factura (quantity, unit_price, tax_rate)
- `InvoiceCustomer` — datos del cliente
- `InvoiceCreate/Resp` — facturas completas
- `BillingConfigCreate/Update/Resp` — configuración de billing
- Edge cases: NIT inválido, cantidades negativas, campos requeridos faltantes

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `backend/app/schemas/billing.py` | Los schemas que testea |
| `backend/tests/billing/test_billing_models.py` | DEPRECADO — estos tests lo reemplazan para validación |

### Puntos clave para revisión
- [ ] Cubre todos los schemas en `billing.py`
- [ ] Tests de edge cases (valores límite, campos opcionales, validaciones)
- [ ] NO usa SQLAlchemy ni BD — solo Pydantic `ValidationError`

---

## 26. `backend/tests/billing/test_billing_models.py`

**Estado:** DEPRECADO (342 líneas)

### ¿Por qué se deprecó?
Tests que validaban modelos SQLAlchemy de billing. Los modelos fueron deprecados,
así que sus tests también.

### ¿Quién cumple esa función ahora?

| Función anterior | Reemplazo |
|-----------------|-----------|
| Validar modelos ORM | `test_billing_schemas.py` (Pydantic, #25) |
| Validar CRUD DB | `test_billing_edge_functions.py` (via Edge Functions, #15) |
| Validar integración | `test_billing_integration.py` (flujos completos, #27) |

### Puntos clave para revisión
- [ ] Tiene header `DEPRECATED` correcto
- [ ] NO eliminarlo aún — fecha eliminación Abril 2026
- [ ] Ningún test runner lo ejecuta activamente (verificar `pytest.ini` excludes)

---

## 27. `backend/tests/integration/billing/test_billing_integration.py`

**Estado:** NUEVO (386 líneas)

### ¿Por qué existe?
Tests de integración que validan flujos completos de billing contra Supabase.
A diferencia de `test_billing_edge_functions.py` (#15) que testea cada acción individual,
este archivo testea flujos end-to-end:

### ¿Qué función cumple?
Flujos de integración:
- Config → Resoluciones → Crear factura → Validar → Nota crédito (flujo completo)
- Manejo de resoluciones agotadas
- Aislamiento entre tenants (tenant_000001 no ve datos de tenant_000002)
- Errores de validación (invoice sin resolución activa, etc.)

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `backend/tests/integration/billing/test_billing_edge_functions.py` (#15) | Tests por acción individual (complementario) |
| `backend/app/core/client/edge_function_helper.py` (#24) | Clase que usa para llamar Edge Functions |
| `supabase/functions/billing-operations/index.ts` (#2) | Edge Function que se testea |

### Puntos clave para revisión
- [ ] Fixtures crean datos de prueba reales (config, resoluciones)
- [ ] Tests dependen de Supabase local corriendo (`supabase start`)
- [ ] Valida aislamiento multi-tenant

---

## 28. `backend/tests/_deprecated/test_auth_integration.py`

**Estado:** DEPRECADO/MOVIDO (323 líneas)

### ¿Por qué se deprecó?
Tests de integración de auth que fueron movidos a `_deprecated/` durante
el refactor de autenticación. Usaban patrones de importación que ya no
aplican y testeaban flujos que ahora maneja `auth-operations` Edge Function.

### ¿Quién cumple esa función ahora?

| Función anterior | Reemplazo |
|-----------------|-----------|
| Tests de login/register | Tests directos contra router `auth.py` (TBD) |
| Tests de verify/refresh token | `test_auth_edge_functions.py` (#16) |
| Tests de change/reset password | `test_auth_edge_functions.py` (#16) |

### Puntos clave para revisión
- [ ] Movido a `_deprecated/` (no eliminado)
- [ ] Importaciones comentadas — no ejecutable
- [ ] Funcionalidad cubierta por `test_auth_edge_functions.py` (#16)

---

## 29. `backend/tests/_deprecated/test_auth_unit.py`

**Estado:** DEPRECADO/MOVIDO (306 líneas)

### ¿Por qué se deprecó?
Tests unitarios de auth (validadores, payload builders, manejo de errores).
Movidos a `_deprecated/` porque testean módulos como `AuthContextValidator`
y `PayloadBuilder` que fueron reorganizados.

### ¿Quién cumple esa función ahora?
Parcialmente cubierto por `test_auth_edge_functions.py`, pero tests unitarios
de `auth_context.py` necesitan reescribirse en el futuro.

### Puntos clave para revisión
- [ ] Movido a `_deprecated/` (no eliminado)
- [ ] Tests de `AuthContextValidator` y `PayloadBuilder` son útiles — migrar a nueva ubicación

---

## 30. `docs/billing_api.md`

**Estado:** NUEVO (706 líneas)

### ¿Por qué existe?
Documentación completa del sistema de facturación electrónica DIAN.
Es la referencia principal para entender billing-operations.

### ¿Qué función cumple?
Documenta:
- Arquitectura del sistema de billing (Edge Functions → RPCs → tenant tables)
- 9 acciones de `billing-operations` con request/response examples
- Integración con Factus API (OAuth2, endpoints, flujo)
- Compliance DIAN (resoluciones, CUFE, notas crédito)
- Ejemplos de llamada desde FastAPI via `EdgeFunctionHelper`

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `supabase/functions/billing-operations/index.ts` (#2) | La implementación que documenta |
| `sql/schema_migration/001_billing_rpcs.sql` (#6) | Los RPCs que documenta |
| `docs/billing_integration_summary_feb_2026.md` (#31) | Resumen complementario |
| `docs/endpoints_frontend.md` | Documentación de otros endpoints (patrón similar) |

### Puntos clave para revisión
- [ ] Los request/response examples coinciden con la implementación actual
- [ ] Los nombres de RPCs coinciden con `001_billing_rpcs.sql`
- [ ] No contiene secretos ni credenciales reales

---

## 31. `docs/billing_integration_summary_feb_2026.md`

**Estado:** NUEVO (161 líneas)

### ¿Por qué existe?
Resumen ejecutivo de la integración de billing, creado como registro de las
decisiones tomadas y el trabajo completado durante la sesión de Feb 2026.

### ¿Qué función cumple?
Documenta:
- Qué se analizó (módulos de `supabase_copy/backend-facturacion/`)
- Conflictos identificados (SQLite vs Supabase, SQLModel vs Pydantic)
- Decisiones de arquitectura (Edge Functions + RPCs, no SQLAlchemy)
- Plan de implementación y estado de cada fase

### Puntos clave para revisión
- [ ] Estado de cada fase refleja la realidad actual
- [ ] No contradice `docs/billing_api.md`

---

## 32. `openmemory/memory_auth_billing_integration_2026-02-06.md`

**Estado:** NUEVO (469 líneas)

### ¿Por qué existe?
Archivo de memoria de sesión — registra detalladamente todo lo que se hizo
durante la integración de auth + billing el 6 de febrero de 2026.
Parte del sistema OpenMemory para preservar contexto entre sesiones.

### ¿Qué función cumple?
Registra:
- Edge Function auth-operations: acciones, cambios, decisiones
- Edge Function billing-operations: reescritura completa, patrón callRpc
- Migraciones SQL: RPCs y tablas creadas
- Tests creados y deprecados
- Arquitectura actual (diagrama)

### Archivos relacionados

| Archivo | Relación |
|---------|----------|
| `openmemory.md` (#18) | Índice principal del proyecto |
| `openmemory/openmemory_context_memory.md` | Memorias de otras sesiones |
| `docs/billing_integration_summary_feb_2026.md` (#31) | Resumen ejecutivo (más conciso) |

### Puntos clave para revisión
- [ ] No contiene secretos
- [ ] Es consistente con `openmemory.md`

---

## Diagrama de dependencias

```
Frontend / FastAPI Router (auth.py #23)
        │
        ▼
EdgeFunctionHelper (#24) ─── schemas/billing.py (#22)
        │  HTTP POST
        ▼
Edge Function (supabase/functions/)
  ├── auth-operations (#1)  → supabaseAdmin / anonClient (Supabase Auth API)
  └── billing-operations (#2) → callRpc() ──┐
        │                                    │
        │  Imports from _shared/             │
        ▼                                    │
  supabase-client.ts (#21)                   │
  types.ts (#5) ── types_auth_operations.ts (#3)
                 └─ types_billing_operations.ts (#4)
        ┌────────────────────────────────────┘
        ▼
  RPCs en public schema (#6: 001_billing_rpcs.sql)
        │  SECURITY DEFINER
        ▼
  Tablas en tenant schema (#7: 002_billing_tables.sql + #19: migración CLI)
    ├── billing_config
    ├── billing_resolutions
    └── invoices

  Provisioning (#20): create_store_tenant → apply_tenant_billing_tables()
```

### Relación entre archivos SQL

```
sql/schema_migration/                  supabase/migrations/
├── 001_billing_rpcs.sql (#6)          ├── 20260206000000_add_billing_tables.sql (#19)
│   └─ 9 RPCs SECURITY DEFINER        │   └─ apply_tenant_billing_tables() [automático]
├── 002_billing_tables.sql (#7)        └── 20260206000100_update_create_store_tenant_billing.sql (#20)
│   └─ apply_tenant_billing_tables()       └─ create_store_tenant() + billing
└── README.md (#8)

⚠️ 002 y #19 definen la MISMA función.
   supabase/migrations/ = deploy automático
   sql/schema_migration/ = referencia/manual
```

### Mapa de tests

```
backend/tests/
├── billing/
│   ├── test_billing_schemas.py (#25)     ✅ Pydantic validation (unit)
│   └── test_billing_models.py (#26)      ❌ DEPRECATED (SQLAlchemy)
├── integration/
│   ├── billing/
│   │   ├── test_billing_edge_functions.py (#15)  ✅ 9 acciones individuales
│   │   └── test_billing_integration.py (#27)     ✅ Flujos end-to-end
│   └── auth/
│       └── test_auth_edge_functions.py (#16)     ✅ 5 acciones auth
└── _deprecated/
    ├── test_auth_integration.py (#28)    ❌ DEPRECATED
    └── test_auth_unit.py (#29)           ❌ DEPRECATED
```

---

## Checklist de revisión global

### Consistencia de arquitectura
- [ ] Ningún archivo nuevo importa SQLAlchemy
- [ ] Ningún archivo nuevo usa `database.py` o `get_db()`
- [ ] Todos los Edge Functions actualizados importan de `_shared/`
- [ ] Todos los RPCs son SECURITY DEFINER + REVOKE/GRANT service_role
- [ ] `schemas/billing.py` (#22) y `types_billing_operations.ts` (#4) son consistentes en campos

### Archivos deprecados — acción pendiente
- [ ] Buscar imports residuales de `backend/app/models/billing.py`
- [ ] Buscar imports residuales de `backend/app/models/inventory.py`
- [ ] Buscar imports residuales de `backend/app/models/tables.py`
- [ ] Buscar imports residuales de `backend/app/database.py`
- [ ] Buscar uso de `get_db` en routers activos
- [ ] Verificar que `test_billing_models.py` (#26) está excluido del test runner
- [ ] Verificar que `_deprecated/` no se ejecuta en pytest

### SQL/Migraciones antes de deploy
- [ ] Aplicar migraciones Supabase CLI: `supabase db push` (aplica #19 y #20)
- [ ] Aplicar `001_billing_rpcs.sql` (#6) manualmente (9 RPCs)
- [ ] Para tenants **existentes**: `SELECT apply_tenant_billing_tables('tenant_000001')`
- [ ] Verificar que `002_billing_tables.sql` (#7) y `20260206000000` (#19) no conflictan (misma función)
- [ ] Verificar que `create_store_tenant()` (#20) coincide con `sql/rcps/create_store_tenant.sql`
- [ ] Revisar almacenamiento de `factus_client_secret` (plaintext vs vault)

### Deno / Edge Functions
- [ ] `supabase-client.ts` (#21) usa `esm.sh` (no `jsr:`)
- [ ] `auth-operations` (#1) importa de `_shared/` (no inline `createClient`)
- [ ] `billing-operations` (#2) usa solo `callRpc()` (no `.from()`)
- [ ] `types.ts` (#5) tiene 6 re-exports (tenant, superadmin, tenant_user, schema, auth, billing)
- [ ] `deno.json` de cada función define imports correctos

### Tests
- [ ] Ejecutar `test_billing_schemas.py` (#25) — unit tests, sin red
- [ ] Ejecutar `test_billing_edge_functions.py` (#15) contra Supabase local
- [ ] Ejecutar `test_billing_integration.py` (#27) contra Supabase local
- [ ] Ejecutar `test_auth_edge_functions.py` (#16) contra Supabase local
- [ ] Verificar que tests deprecados (#26, #28, #29) NO corren
- [ ] Verificar que tests existentes no están rotos por deprecaciones

### Documentación
- [ ] `docs/billing_api.md` (#30) coincide con implementación actual
- [ ] `openmemory.md` (#18) no menciona SQLAlchemy como activo
- [ ] `openmemory/memory_auth_billing_integration_2026-02-06.md` (#32) es consistente
