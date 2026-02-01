# Tasks Guide — PBI System (Actualizado Feb 2026)

Propósito: definir formato y convenios para Product Backlog Items (PBI) usados en el proyecto SETOI tras consolidación de planes.

Carpeta: `.github/plans/tasks`

## Estado Actual
- ✅ **Consolidación completada**: De 17 PBIs obsoletos a 8 PBIs focalizados
- ✅ **Plan maestro**: [general-plan.instructions.md](../general-plan.instructions.md)
- ✅ **Archivos obsoletos**: Marcados como deprecated o archivados

## Convención de nombres
- `PBI-001-<slug>.md` — Nuevos PBIs consolidados (001-008)
- `PBI-0001-<slug>.md` — PBIs obsoletos (movidos a archive/)

## Formato recomendado (plantilla actualizada)

```markdown
# PBI-001: Título del PBI

## Epic
Fase X - Nombre de la Fase

## Resumen  
Descripción corta del objetivo del PBI.

## Estado Base
- ✅ **Completado**: Infraestructura base
- ❌ **Pendiente**: Funcionalidad específica

## User Stories
- **Como** usuario/desarrollador/sistema
- **Quiero** funcionalidad específica
- **Para** beneficio concreto

## Acceptance Criteria
- [ ] Criterio 1 específico y verificable
- [ ] Criterio 2 con métricas cuando aplique
- [ ] Criterio 3 con tests/validación

## Technical Implementation
```code
// Ejemplo técnico
```

## Files to Create/Modify
- `path/file1.py` (new/modify)
- `path/file2.ts` (new)

## Dependencies
- Depends on: PBI-XXX
- Enables: PBI-YYY
- Integrates with: existing functionality

## Definition of Done
- [ ] Código implementado y reviewed
- [ ] Tests pasan (unit + integration cuando aplique)
- [ ] Documentation actualizada
- [ ] Performance/security validados

## Priority: High/Medium/Low
## Effort: X story points
## Assignee: Backend Team
```

## PBIs Activos (Post-Consolidación)

### Estado: 8 PBIs Focalizados (55 story points total)

| PBI | Epic | Prioridad | Effort | Estado |
|-----|------|-----------|--------|---------|
| **[PBI-001](PBI-001-tenant-token-system.md)** | Fase 1 - FastAPI Integration | High | 8sp | Ready |
| **[PBI-002](PBI-002-cookie-management-integration.md)** | Fase 1 - FastAPI Integration | High | 5sp | Ready |
| **[PBI-003](PBI-003-migrate-protected-routers.md)** | Fase 2 - Router Migration | High | 13sp | Ready |
| **[PBI-004](PBI-004-migrate-private-routers.md)** | Fase 2 - Router Migration | High | 8sp | Ready |
| **[PBI-005](PBI-005-business-operations-edge-function.md)** | Fase 2 - Router Migration | Medium | 8sp | Ready |
| **[PBI-006](PBI-006-integration-tests-edge-functions.md)** | Fase 3 - Testing | Medium | 5sp | Ready |
| **[PBI-007](PBI-007-dns-tenant-routing-enhancement.md)** | Fase 4 - Polish | Low | 5sp | Future |
| **[PBI-008](PBI-008-security-headers-rate-limiting.md)** | Fase 4 - Polish | Low | 3sp | Future |

### PBIs Históricos (Archivados)
- `PBI-0001` a `PBI-0017` → Movidos a `archive/` vía [cleanup script](../../scripts/cleanup_obsolete_pbis.sh)
- Estado: ✅ Completados, 🔄 Evolucionados, o ⏸️ Postponed
- Ver: [Migration Map](archive/MIGRATION_MAP.md) para trazabilidad


## Proceso Actualizado (Post-Consolidación)

### Obligaciones al crear una PBI
- **Plan maestro**: Referenciar [general-plan.instructions.md](../general-plan.instructions.md)
- **Epic/Fase**: Especificar epic (Fase 1-4) y dependencies
- **Estado base**: Documentar qué infraestructura ya existe vs qué falta
- **Integration**: Cómo se conecta con Supabase CLI + Edge Functions existentes
- **Tests**: Especificar qué Bruno collections o test utilities usar

### Workflow Recomendado
1. **Crear PBI** usando template actualizado
2. **Revisar dependencies** con PBIs anteriores
3. **Validar con infraestructura** existente (Supabase CLI, Edge Functions)
4. **Implementar** con tests usando utilities reutilizables
5. **Documentar** resultado en openmemory.md

### Integración con Supabase CLI
```bash
# Setup para desarrollo de PBIs
supabase start                    # Stack completo
supabase migration list          # Ver 47 migraciones aplicadas
supabase functions serve         # 5 Edge Functions disponibles

# Testing PBI implementation
curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
  -H 'Authorization: Bearer <SERVICE_ROLE>' \
  -d '{"action": "list"}'
```


## Ejemplo Completo (PBI Actualizado)

```markdown
# PBI-001: FastAPI Edge Functions Client Integration

## Epic
Fase 1 - FastAPI Integration

## Resumen  
Integrar FastAPI con las 5 Edge Functions ya operativas.

## Estado Base
- ✅ **Edge Functions**: 5 operativas + 25 RPCs
- ❌ **FastAPI**: Aún usa direct DB queries

## User Stories
- **Como** backend FastAPI
- **Quiero** usar Edge Functions existentes
- **Para** eliminar direct DB access

## Acceptance Criteria
- [ ] EdgeFunctionClient integrado
- [ ] Tests con Bruno collections
- [ ] Error handling preservado

## Dependencies
- Depends on: Infraestructura Supabase existente (✅ completado)
- Enables: PBI-003, PBI-004

## Priority: High
## Effort: 8 story points
```

## Links Importantes
- **Plan maestro**: [general-plan.instructions.md](../general-plan.instructions.md)
- **Estado real**: [supabase-cli-improvement-plan.md](../supabase-cli-improvement-plan.md) (info histórica)
- **Navegación**: [README.md](../README.md)
- **Cleanup script**: [cleanup_obsolete_pbis.sh](../../scripts/cleanup_obsolete_pbis.sh)
