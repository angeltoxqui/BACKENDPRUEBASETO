# SETOI Backend - Plan Integral Actualizado

## 📚 NAVEGACIÓN DE PLANES

### Plan Principal
- **[general-plan.instructions.md](general-plan.instructions.md)** - Plan maestro unificado con todas las fases

### Estado Real (según supabase-cli-improvement-plan.md)
- ✅ **Supabase Infrastructure**: 47 migraciones aplicadas, 5 Edge Functions operativas
- ✅ **CLI Workflow**: `supabase start` + `.env.local` establecido
- ✅ **RPCs**: 25+ funciones `SECURITY DEFINER` implementadas
- ❌ **FastAPI Integration**: Aún usa direct DB queries

### PBIs Activos (Enfoque Real)
| PBI | Título | Epic | Prioridad | Effort |
|-----|--------|------|-----------|---------|
| **[PBI-001](tasks/PBI-001-tenant-token-system.md)** | FastAPI Edge Functions Client | Fase 1 - Integration | High | 8sp |
| **[PBI-002](tasks/PBI-002-cookie-management-integration.md)** | Eliminate FastAPI Auth Endpoints | Fase 1 - Integration | High | 5sp |
| **[PBI-003](tasks/PBI-003-migrate-protected-routers.md)** | Public Schema → Edge Functions | Fase 2 - Migration | High | 13sp |
| **[PBI-004](tasks/PBI-004-migrate-private-routers.md)** | Tenant Operations → Edge Functions | Fase 2 - Migration | High | 8sp |
| **[PBI-005](tasks/PBI-005-business-operations-edge-function.md)** | Tenant-Specific Edge Functions | Fase 2 - Migration | Medium | 8sp |
| **[PBI-006](tasks/PBI-006-integration-tests-edge-functions.md)** | Integration Tests Edge Functions | Fase 3 - Testing | Medium | 5sp |
| **[PBI-007](tasks/PBI-007-dns-tenant-routing-enhancement.md)** | DNS Tenant Routing Enhancement | Fase 4 - Polish | Low | 5sp |
| **[PBI-008](tasks/PBI-008-security-headers-rate-limiting.md)** | Security Headers & Rate Limiting | Fase 4 - Polish | Low | 3sp |

**Total Effort:** 55 story points (~4-6 semanas con infraestructura existente)

## �️ SETUP DESARROLLO (SUPABASE CLI)

### Comandos Esenciales
```bash
# Levantar stack completo
supabase start

# Ver estado de migraciones (47 aplicadas)
supabase migration list

# Aplicar nuevas migraciones
supabase migration up

# Deploy Edge Functions
supabase functions serve

# Testing con Bruno Collections  
# Ubicación: api_test/Supabase local test/
```

### Variables .env.local
```bash
# Supabase (local development)
SUPABASE_URL=http://127.0.0.1:54321
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
SUPABASE_JWKS_URL=http://127.0.0.1:54321/auth/v1/.well-known/jwks.json

# Database (Supabase local PostgreSQL)  
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres
MASTER_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres

# Tenant Configuration
TENANT_HOST_MAP_JSON='{"tenant-000001.localhost": "tenant_000001"}'
TENANT_ORIGINS_JSON='{"tenant_000001": ["http://localhost:3000"]}'
```

### Edge Functions Disponibles (5 operativas)
- `tenant_management` - Provisioning, CRUD tenants  
- `superadmin_management` - CRUD superadmins
- `tenant_user_management` - CRUD tenant users
- `auth_management` - Authentication operations
- `schema_management` - Migration tracking

## 🎯 ENFOQUE CORREGIDO

### Situación Real
1. **✅ Infraestructura Supabase**: Completamente implementada y validada
2. **✅ Edge Functions**: 5 functions + 25 RPCs operativas con Bruno tests
3. **✅ Supabase CLI**: Workflow establecido con `.env.local`
4. **❌ FastAPI**: Aún no integrado con Edge Functions existentes

### Priorización Real
- **FASE 1**: Integrar FastAPI con Edge Functions existentes
- **FASE 2**: Migrar routers public schema → Edge Functions  
- **FASE 3**: Crear Edge Functions tenant-specific
- **FASE 4**: Tests y optimizaciones

### Reutilización de Código (Tests)
**Bruno Collections existentes**:
- `api_test/Supabase local test/superadmin management/`
- `api_test/Supabase local test/tenant management/`  
- `api_test/Supabase local test/tenant users management/`

**Test pattern**:
```bash
# Validar Edge Function directa
curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
  -H 'Authorization: Bearer <SERVICE_ROLE>' \
  -d '{"action": "list"}'

# Luego validar FastAPI proxy (mismo resultado)
curl -X GET 'http://localhost:8000/api/v1/superadmin/tenants/' \  
  -H 'Authorization: Bearer <JWT>'
```

## 🔄 MIGRACIÓN DE ARCHIVOS OBSOLETOS

Los siguientes planes han sido marcados como deprecated pero preservan información histórica valiosa:

- ~~supabase-endpoints-plan.md~~ → Redirige a plan unificado
- ~~supabase-cli-improvement-plan.md~~ → Información base para implementación actual
- ~~PBI-0001 a PBI-0017~~ → Script cleanup disponible en `scripts/cleanup_obsolete_pbis.sh`

## 📋 PRÓXIMOS PASOS

1. **Implementar PBI-001**: Tenant Token System (primera prioridad)
2. **Refactor tests**: Crear utilities reutilizables 
3. **Migration plan**: Routers protected → Edge Functions
4. **Integration**: FastAPI ↔ Edge Functions testing

## 📞 SOPORTE

Para dudas sobre el plan:
- **Plan maestro**: [general-plan.instructions.md](general-plan.instructions.md)
- **PBI específico**: Ver archivos individuales en `/tasks/`
- **Arquitectura actual**: `/docs/backend_details.md`
- **Setup local**: `/docs/QUICK_START.md`

---
**Última actualización**: Febrero 1, 2026  
**Enfoque**: Unificación Edge Functions + Tenant Tokens + Test Reusability