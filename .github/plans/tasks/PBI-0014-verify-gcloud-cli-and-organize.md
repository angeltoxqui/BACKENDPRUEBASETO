---
ID: PBI-0014
Title: Verificar con gcloud CLI y organizar DB para producción
Status: Proposed
Priority: P1
Owner: TBD
Estimate: 2d
Created: 2026-01-18
Tags: gcloud, cloudsql, infra, production
---

## Descripción
Usar `gcloud` CLI para inspeccionar Cloud SQL instances, exportar configuraciones, revisar usuarios/roles y aplicar recomendaciones de producción (backups, replicas, flags). Documentar pasos y aplicar cambios mínimos requeridos.

## Acceptance Criteria
- [ ] Inventario de instancias Cloud SQL y configuración exportada
- [ ] Backups y mantenimiento programados configurados para producción
- [ ] Recomendaciones de performance (flags, cpu/memory) registradas

## Steps
1. Listar instancias: `gcloud sql instances list`.
2. Exportar settings y analizarlos.
3. Plan de ajuste y aplicar en entorno staging.
