---
# SETOI Backend - Plan Maestro Unificado
**Migración FastAPI + Supabase a Arquitectura Edge Functions**

## 🎯 OBJETIVO PRINCIPAL
Unificar el backend FastAPI con Supabase eliminando direct DB access, implementando tenant tokens reutilizables (3 meses), y migrando toda la lógica de negocio a Edge Functions manteniendo la compatibilidad de API.

## 📊 ESTADO ACTUAL (Febrero 2026)
### ✅ COMPLETADO
- **Supabase Infrastructure**: 47 migraciones aplicadas exitosamente
- **Edge Functions**: 5 operativas (`tenant_management`, `superadmin_management`, etc.)
- **RPCs**: 25+ funciones `SECURITY DEFINER` implementadas y validadas
- **Database Schema**: Todas las tablas public (tenants, superadmins, tenant_users) + RLS policies
- **CLI Workflow**: `supabase start`, migraciones locales, Edge Functions deployment
- **Environment**: `.env.local` para desarrollo con Supabase CLI
- **Email-based Management**: Sistema de identificación por email implementado
- **Tenant Provisioning**: RPC `create_store_tenant()` completamente funcional
- **Security**: JWKS validation, tenant middleware, search_path management
- **✅ Technical Debt Cleanup**: Test infrastructure completamente refactorizada (Feb 2026)
  - Import paths estandarizados (`core.client.*`)
  - EdgeFunctionHelper API usando HTTPException pattern
  - Fixtures centralizadas, eliminada duplicación
  - Router structure simplificada
  - 24/56 tests passing, issues pendientes documentados

### 🔄 EN PROGRESO
- **FastAPI Integration**: ⏳ EdgeFunctionClient por implementar (PBI-001 preparado)
- **Public Layer Migration**: ⏳ Superadmin, tenant_users pendiente migración completa
- **Edge Function Proxies**: ⏳ Routers public/* por migrar a Edge Functions
- **Test Infrastructure**: ⏳ 32 tests failing (async config, missing methods) - próximo sprint

### 📋 PRINCIPIOS TÉCNICOS
- **Zero Direct DB**: Toda lógica vía Edge Functions
- **Tenant Tokens**: 3 meses cache, renovación automática
- **API Compatibility**: Mantener response schemas existentes
- **Code Reuse**: Migrar lógica actual, no reescribir
- **DNS Resolution**: tenant-{id}.domain.com → tenant_schema

## 🚀 FASES DE IMPLEMENTACIÓN

### ✅ FASE 0: TECHNICAL DEBT CLEANUP (COMPLETADA - Feb 2026)
**Objetivo:** Limpiar deuda técnica en infraestructura de tests antes de implementar nueva funcionalidad.

**Entregables Completados:**
- ✅ Import path inconsistencies corregidas (`core.supabase` → `core.client`)
- ✅ EdgeFunctionHelper API refactorizada (HTTPException pattern) 
- ✅ Fixtures centralizadas en `backend/tests/utils/fixtures.py`
- ✅ Router structure simplificada (eliminados imports inexistentes)
- ✅ Test infrastructure documentada y estabilizada
- ✅ **MODULAR ARCHITECTURE IMPROVEMENTS (Feb 3, 2026):**
  - **SupabaseRequestManager wrapper methods**: get_public_api_key(), get_service_api_key(), build_headers(), get_supabase_url() que delegan a funciones existentes
  - **Response helpers centralizados**: backend/tests/utils/response_helpers.py con assert_ok(), assert_auth_required(), etc.
  - **EdgeFunctionHelper @classmethod refactor**: Eliminación de necesidad de instanciación para llamadas
  - **DRY principle**: Todos los wrappers reutilizan arquitectura existente sin duplicar código

**Resultado:** Base limpia y modular para implementar PBI-001 y siguientes fases.

### FASE 1: FASTAPI → EDGE FUNCTIONS INTEGRATION (1-2 semanas)
**Objetivo:** Integrar FastAPI con las Edge Functions ya operativas, eliminando direct DB access.

**Estado Base:**
- ✅ Edge Functions: 5 functions deployed y funcionando
- ✅ RPCs: 25+ functions con tenant provisioning completo
- ✅ Supabase CLI: Workflow establecido con `.env.local`
- ✅ Test Infrastructure: Limpia y lista para implementación
- ⏳ FastAPI: Aún usa direct DB queries

**Entregables:**
- `EdgeFunctionClient` integrado con `backend/app/core/client/edge_client.py` existente
- Router proxies: FastAPI → Edge Functions calls
- Eliminación auth endpoints propios → usar Supabase Auth directo
- Tests integración FastAPI ↔ Edge Functions

**PBIs relacionados:** PBI-001, PBI-002

### FASE 2: ROUTER MIGRATION (2-3 semanas)
**Objetivo:** Migrar routers FastAPI para usar Edge Functions como proxy.

**Estado Base:**
- ✅ Public schema RPCs: tenant_management, superadmin_management funcionando
- ⏳ Tenant-specific RPCs: inventory, orders, tables (por crear)
- ⏳ FastAPI routers: usan direct DB access

**Entregables:**
- Public schema migration: superadmin, tenant_user endpoints → Edge Functions
- Nuevas Edge Functions: inventory_management, orders_management, tables_management  
- FastAPI router refactor: protected/private → Edge proxies
- API compatibility maintained (response schemas)

**PBIs relacionados:** PBI-003, PBI-004

### FASE 3: EDGE FUNCTIONS EXPANSION (2 semanas)
**Objetivo:** Crear Edge Functions faltantes para business operations.

**Entregables:**
- business_operations Edge Function
- user_management Edge Function
- reporting Edge Function
- Integration tests FastAPI ↔ Edge

**PBIs relacionados:** PBI-005, PBI-006

### FASE 4: SECURITY & DNS ENHANCEMENT (1 semana)
**Objetivo:** Hardening de seguridad y mejora de tenant resolution.

**Entregables:**
- DNS-based tenant routing refinement
- Security headers enhancement
- Rate limiting implementation
- Audit logging

**PBIs relacionados:** PBI-007, PBI-008

### FASE 5: BILLING INTEGRATION (✅ COMPLETADA - 6 Feb 2026)
**Objetivo:** Integrar módulo de facturación colombiana (DIAN) desde supabase_copy/ al sistema centralizado.

**Estado Base:**
- ✅ Módulo billing: FastAPI app independiente con SQLModel + SQLite
- ✅ Factus Integration: OAuth2 + API para facturación electrónica DIAN
- ✅ Edge Functions architecture: billing-operations implementada
- ✅ Schema Integration: Tablas billing adaptadas a Supabase schema

**Entregables Completados:**
- ✅ billing-operations Edge Function con skeleton de lógica Factus API (9 actions)
- ✅ Billing schema migration a Supabase (tenant schemas) - Migration 20260206000000
- ✅ SQLAlchemy models (BillingResolution, Invoice, BillingConfig) con 50+ unit tests
- ✅ Pydantic schemas (20+ schemas) con validación DIAN
- ✅ Legacy routers deprecados con migration comments (7 files → #deprecated/)
- ✅ Integration test skeleton preparado
- ✅ Documentación completa en docs/billing_api.md
- ✅ openmemory.md actualizado con detalles de implementación

**Handlers Operacionales:**
- ✅ get_config: Obtener configuración billing del tenant
- ✅ list_invoices: Listar facturas con filtros
- ✅ get_invoice: Obtener factura específica
- ✅ list_ranges: Listar resoluciones DIAN

**Handlers Pendientes (PLACEHOLDER):**
- 🚧 create_invoice: Requiere integración Factus API + CUFE generation
- 🚧 update_config: Requiere encryption layer para credenciales
- 🚧 sync_ranges: Sincronización con Factus API
- 🚧 validate_invoice: Validación DIAN vía Factus
- 🚧 create_credit_note: Creación de notas crédito

**PBIs relacionados:** 
- ✅ PBI-012 (Billing Schema Integration) - COMPLETADO
- ✅ PBI-013 (Factus API Edge Function Implementation) - PARCIAL (skeleton listo, Factus API pendiente)
- ✅ PBI-014 (Billing Router Integration & Legacy Deprecation) - COMPLETADO

**Considerations:**
- ✅ Adaptado SQLModel → SQLAlchemy + Supabase patterns
- 🚧 Factus OAuth2 flow pendiente implementación en Edge Function
- 🚧 Billing triggers con orders workflow pendiente
- ✅ DIAN compliance requerimientos documentados y validaciones implementadas

**Próximos pasos para finalizar:**
1. Obtener credenciales Factus API para testing
2. Implementar OAuth2 client en Edge Function
3. Completar handlers PLACEHOLDER con llamadas Factus API
4. Implementar encryption para credenciales sensibles
5. Integrar auto-invoicing con orders workflow
6. Email delivery y PDF generation

## 🛠️ SETUP & ENVIRONMENT

### Desarrollo Local (Supabase CLI)
```bash
# Levantar stack completo
supabase start

# Aplicar migraciones (47 total implementadas)
supabase migration up

# Deploy Edge Functions localmente
supabase functions serve

# Aplicar cambios a remoto
supabase db push --dry-run
supabase db push
```

### Variables de Entorno
**Archivo:** `.env.local` (desarrollo con Supabase CLI)
```bash
# Supabase (local development)
SUPABASE_URL=http://127.0.0.1:54321
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
SUPABASE_JWKS_URL=http://127.0.0.1:54321/auth/v1/.well-known/jwks.json

# Database (local PostgreSQL)
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres
MASTER_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres

# Tenant Configuration
TENANT_HOST_MAP_JSON='{"tenant-000001.localhost": "tenant_000001"}'
TENANT_ORIGINS_JSON='{"tenant_000001": ["http://localhost:3000"]}'
```

### Stack Actual
- **Database**: PostgreSQL via Supabase (local: port 54322)
- **Auth**: Supabase Auth (local: incluido en :54321)
- **Edge Functions**: Deno runtime (local: :54321/functions/v1/)
- **Backend**: FastAPI (local: :8000)
- **CLI**: Supabase CLI para migraciones y deployment
### Supabase CLI Testing
```bash
# Reset y recrear DB local
supabase db reset --linked

# Validar migraciones
supabase migration list
supabase migration up

# Test Edge Functions
curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
  -H 'Authorization: Bearer <SERVICE_ROLE_KEY>' \
  -H 'Content-Type: application/json' \
  -d '{"action": "list"}'
```

### Bruno API Collections
**Ubicación**: `api_test/Supabase local test/`
- Tenant Management tests
- Superadmin Management tests  
- Tenant User Management tests
- Schema Migration tests
### Test Utilities (backend/tests/utils/)
```python
# test_helpers.py - Funciones reutilizables
def get_auth_headers(tenant_id: str, role: str = "admin") -> dict:
    """Headers estándar para autenticación"""
    
def get_test_payload(action: str, data: dict) -> dict:
    """Payload estándar para Edge Functions"""
    
def assert_edge_fastapi_match(endpoint: str, payload: dict):
    """Verificar que FastAPI proxy = Edge Function direct"""

# tenant_fixtures.py - Fixtures compartidas
@pytest.fixture
def mock_tenant_token():
    """Token tenant válido para tests"""
    
@pytest.fixture 
def edge_client():
    """Cliente configurado para Edge Functions"""
```

### Reutilización en Core
- **edge_client.py**: Cliente Supabase configurado ✓
- **cookies_management.py**: Manejo de tenant tokens
- **request_management.py**: Headers y payloads estándar

## 📋 PRODUCT BACKLOG ITEMS (PBIs)

### PBI-001: Implementar Tenant Token System
**Epic:** Fase 1 - Token System  
**Priority:** High  
**Effort:** 8 story points  

### PBI-002: Cookie Management Integration
**Epic:** Fase 1 - Token System  
**Priority:** High  
**Effort:** 5 story points  

### PBI-003: Migrate Protected Routers to Edge Proxies
**Epic:** Fase 2 - Router Refactor  
**Priority:** High  
**Effort:** 13 story points  

### PBI-004: Migrate Private Routers to Edge Proxies  
**Epic:** Fase 2 - Router Refactor  
**Priority:** High  
**Effort:** 8 story points  

### PBI-005: Create Business Operations Edge Function
**Epic:** Fase 3 - Edge Functions  
**Priority:** Medium  
**Effort:** 8 story points  

### PBI-006: Integration Tests FastAPI ↔ Edge Functions
**Epic:** Fase 3 - Edge Functions  
**Priority:** Medium  
**Effort:** 5 story points  

### PBI-007: DNS Tenant Routing Enhancement
**Epic:** Fase 4 - Security  
**Priority:** Medium  
**Effort:** 5 story points  

### PBI-008: Security Headers & Rate Limiting
**Epic:** Fase 4 - Security  
**Priority:** Medium  
**Effort:** 3 story points  

### PBI-012: Billing Schema Integration to Supabase
**Epic:** Fase 5 - Billing Integration  
**Priority:** High  
**Effort:** 8 story points  

### PBI-013: Factus API Edge Function Implementation
**Epic:** Fase 5 - Billing Integration  
**Priority:** High  
**Effort:** 13 story points  

### PBI-014: Billing Router Integration & Legacy Deprecation
**Epic:** Fase 5 - Billing Integration  
**Priority:** Medium  
**Effort:** 5 story points  

## 🎯 ENTREGA FINAL
- ✅ Zero direct DB queries en FastAPI
- ✅ Tenant tokens funcionando (3 meses)  
- ✅ Edge Functions handling toda la lógica
- ✅ Tests reutilizables y mantenibles
- ✅ DNS-based tenant routing optimizado
- ✅ API compatibility preservada
- ✅ Colombian billing integration (DIAN compliance)
- ✅ Legacy routers deprecated y migrados

**Timeline Actualizado:** 6.5-7.5 semanas total
- Fase 0: ✅ Completada (Technical Debt Cleanup)
- Fase 1: 1-2 semanas (FastAPI → Edge Functions Integration)
- Fase 2: 2-3 semanas (Router Migration)
- Fase 3: 2 semanas (Edge Functions Expansion)
- Fase 4: 1 semana (Security & DNS Enhancement)
- Fase 5: 1.5 semanas (Billing Integration)

## 🔗 ENLACES
- **Documentación técnica**: `/docs/backend_details.md`
- **Setup local**: `/docs/QUICK_START.md`  
- **API contracts**: `/docs/endpoints_*.md`
- **Edge Functions**: `/supabase/functions/`
- **Test examples**: `/backend/tests/integration/`
- Sprint 4: Core APIs + e2e.
- Sprint 5: Alembic, CI/CD, producción.

8. Riesgos críticos
- Tokens sin `tenant_id`: resolver con `public.tenant_users` mapping.
- Uso inseguro de `search_path`: mitigar con whitelist y validación previa en master DB.
- Exposición de `SUPABASE_SERVICE_ROLE_KEY`: usar vault y no loguear.

9. Próximos pasos inmediatos (actualizado Feb 2026)
- ✅ **Technical Debt Cleanup**: Completada limpieza de infrastructure de tests
- ⏳ **Async Test Configuration**: Configurar `pytest-asyncio` para tests async
- ⏳ **SupabaseRequestManager**: Implementar métodos faltantes o actualizar tests
- ⏳ **EdgeFunctionClient Integration**: Implementar PBI-001 core sobre base limpia
- ⏳ **TenantMiddleware**: Implementar resolver `tenant_schema` por Host y/o header
- ⏳ **Router Migration**: Migrar public routers para usar Edge Function proxies

**Comando de validación actual:**
```bash
# Test infrastructure status
uv run python -m pytest backend/tests/public/authentication/unit/auth/test_auth_context.py -v  # ✅ 12/12 passing
uv run python -m pytest backend/tests/public/authentication/unit/ --tb=short  # ⚠️ 32 failing (documentados)
```

---

Actualización (15 Ene 2026)
---------------------------
- Estado: Se aplicaron varios cambios operativos para facilitar testing local y
	la migración a un flujo de CI más limpio.
- Cambios realizados:
	- `Settings` ahora carga por defecto `(.env, .env.local)` y acepta
		`SETTINGS_ENV_FILE` para forzar otro archivo de entorno cuando se necesite.
	- Se añadió soporte para el alias `TEST_MASTER_DATABASE_URL` que
		puede actuar como `MASTER_DATABASE_URL` en entornos de prueba.
	- Tests: se dejó el balance entre unit/integración — unit tests usan
		SQLite por defecto; tests de integración usan `MASTER_DATABASE_URL`.
	- `manage.py`: simplificación de comandos de test — ahora `test` y `test-all`.
		(Se eliminaron `test-unit`, `test-integration` y el alias `all_test`).
	- `pytest.ini` registra el marker `integration` y el test crítico de
		tenancy fue marcado como tal y adaptado para leer el DSN desde Settings.

- Decisiones tomadas:
	- Mantener `.env` como fuente principal de configuración; usar `.env.local`
		para variaciones locales y pruebas rápidas (ej. DSN de Postgres local).
		`.env.local` debe ser mínimo y no contener secretos de producción.
	- No usar `load_dotenv` en runtime: `get_settings()` es la única fuente para
		settings; se permite elegir el archivo con `SETTINGS_ENV_FILE`.

- Pendientes (prioridad):
	- Implementar `TenantMiddleware` (resolver tenant por Host/header). 
	- Implementar `JWKSManager` y dependencias `get_current_user`/
		`get_current_superadmin` en `backend/app/core/security.py`.

Estos cambios se aplicaron para facilitar pruebas locales con Postgres
efímero y para mantener las pruebas unitarias rápidas y deterministas.
