---
name: SETOI - Tasks PRD (Actualizado)
description: Product Requirements Document para gestión de PBIs post-consolidación.
status: active
created: 2026-01-18
updated: 2026-02-01
---

# PRD — Gestión de PBIs y Tasks (Post-Consolidación)

## Executive Summary
Tras la consolidación de planes en febrero 2026, el proyecto SETOI ha evolucionado de 17 PBIs dispersos a 8 PBIs focalizados que reflejan el estado real: integración FastAPI con infraestructura Supabase ya implementada (47 migraciones, 5 Edge Functions, 25+ RPCs).

## Estado Actual vs Objetivo Original
### Antes (Enero 2026)
- 17 PBIs con overlapping scope
- Mix de infrastructure + features sin estado claro
- Planes dispersos: supabase-endpoints-plan, supabase-cli-improvement-plan

### Después (Febrero 2026)  
- **8 PBIs focalizados** (55 story points total)
- **Plan maestro unificado**: [general-plan.instructions.md](../general-plan.instructions.md)
- **Estado real reconocido**: 5 Edge Functions operativas + Supabase CLI workflow

## Objetivos Actualizados
- **Integración**: FastAPI con Edge Functions existentes (no crear desde cero)
- **Eliminación**: Direct DB access → Edge Function proxies
- **Reutilización**: Bruno API collections, test utilities, core modules
- **Compatibilidad**: Mantener response schemas para frontend

## Scope Actualizado
- **8 PBIs activos** en `.github/plans/tasks/PBI-00X-*.md`
- **Archivos obsoletos** movidos a `archive/` con migration map
- **Infraestructura base**: Supabase CLI + Edge Functions como foundation
- **Cleanup automation**: Script para migración de archivos obsoletos

## Success Metrics (Actualizados)
- ✅ **Consolidación**: De 17 PBIs a 8 PBIs focalizados (completado)
- 🎯 **Integration**: 100% FastAPI routers usando Edge Functions (objetivo)
- 🎯 **Tests**: Bruno collections + FastAPI integration tests pasan
- 🎯 **Performance**: Edge Function proxy overhead < 100ms
- 🎯 **Maintenance**: Zero direct DB access en FastAPI

## Process Actualizado
### Workflow PBI
1. **Review state**: Validar con `supabase status` + Edge Functions disponibles
2. **Create PBI**: Usar template actualizado con Epic/Dependencies claras
3. **Implement**: Integrar con infraestructura existente (no recrear)
4. **Test**: Bruno collections + integration tests
5. **Document**: Actualizar openmemory.md + plan maestro

### Desarrollo con Supabase CLI
```bash
# Setup para cualquier PBI
supabase start                    # 47 migraciones + 5 Edge Functions
supabase functions serve         # Desarrollo local

# Validación post-implementación
curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
  -H 'Authorization: Bearer <SERVICE_ROLE>' \
  -d '{"action": "list"}'
```

## PBIs Actuales (Estado Real)

### Fase 1: FastAPI Integration (13 story points)
- **PBI-001** ✅ FastAPI Edge Functions Client Integration (High, 8sp)
- **PBI-002** ✅ Eliminate FastAPI Auth Endpoints (High, 5sp)

### Fase 2: Router Migration (29 story points)  
- **PBI-003** 🔄 Public Schema → Edge Functions (High, 13sp)
- **PBI-004** 🔄 Tenant Operations → Edge Functions (High, 8sp) 
- **PBI-005** 🔄 Tenant-Specific Edge Functions (Medium, 8sp)

### Fase 3: Testing & Polish (13 story points)
- **PBI-006** ⏳ Integration Tests (Medium, 5sp)
- **PBI-007** ⏳ DNS Enhancement (Low, 5sp)
- **PBI-008** ⏳ Security & Rate Limiting (Low, 3sp)

**Total**: 55 story points (~4-6 semanas con infraestructura existente)

## Archivos Obsoletos Identificados
### Para Elimination (Safe to Delete)
- `PBI-0001` a `PBI-0017` → Ya movidos a `archive/` 
- `task.md` → Reemplazado por versión actualizada
- `prd.md` → Reemplazado por versión actualizada

### Infraestructura Obsoleta (Cleanup automático)
Ver: [cleanup_obsolete_pbis.sh](../../scripts/cleanup_obsolete_pbis.sh)
```bash
# Ejecutar cleanup
bash scripts/cleanup_obsolete_pbis.sh

# Resultado esperado:
# - 17 archivos PBI-0XXX movidos a archive/
# - MIGRATION_MAP.md creado para trazabilidad
# - PBIs activos: PBI-001 a PBI-008
```

## Referencias Actualizadas
- **Plan maestro**: [general-plan.instructions.md](../general-plan.instructions.md)
- **Navegación**: [README.md](../README.md)
- **Task guide**: [task.md](task.md) (versión actualizada)
- **Migration map**: [archive/MIGRATION_MAP.md](archive/MIGRATION_MAP.md)
- **Estado real**: supabase-cli-improvement-plan.md (info histórica preservada)

## Acceptance for the PRD (Actualizado)
- ✅ **Consolidación completada**: 17 PBIs → 8 PBIs focalizados
- ✅ **Plan unificado**: Todas las referencias apuntan a general-plan.instructions.md
- ✅ **Cleanup automatizado**: Script disponible para archivos obsoletos
- ✅ **Estado real documentado**: Supabase infrastructure + Edge Functions reconocidas
- 🎯 **Próximo milestone**: PBI-001 (FastAPI Edge Functions Client Integration)
