---
ID: PBI-0009
Title: Preparar despliegue a producción - Epic
Status: Proposed
Priority: P0
Owner: TBD
Estimate: 5d
Created: 2026-01-18
Tags: infra, production, db, supabase, cloudsql
---

## Descripción
Epic que agrupa tareas necesarias para preparar la aplicación y las bases de datos para producción: verificación y hardening de esquemas en Supabase y Cloud SQL, documentación de acceso para frontend, validaciones con CLIs (Supabase/Google Cloud), y formación/skills para operación con Cloud SQL.

## Acceptance Criteria
- [ ] Todos los PBIs hijos creados y asignados
- [ ] Checklist de producción completado y aprobado por el equipo

## Child PBIs
- PBI-0010: Preparar para subir a producción
- PBI-0011: Verificar que la DB de Supabase y Cloud SQL estén bien construidas
- PBI-0012: Crear instructivo de acceso a endpoints para frontend
- PBI-0013: Verificar DB con Supabase CLI y documentar APIs
- PBI-0014: Verificar DB con gcloud CLI y organizar para producción
- PBI-0015: Incluir skills para manejo de Cloud SQL
- PBI-0016: Buscar un MCP para ayuda con Cloud SQL

## Notes
- Referencias: `.github/plans/supabase-endpoints-plan.md`, `openmemory.md`.
