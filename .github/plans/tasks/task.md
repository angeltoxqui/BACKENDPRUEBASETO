# Tasks Guide — PBI System

Propósito: definir formato y convenios para Product Backlog Items (PBI) usados en este repo.

Carpeta: `.github/plans/tasks`

Convención de nombres:
- `PBI-0001-<slug>.md` — cada archivo PBI tiene un identificador único y un slug corto.

Formato recomendado (plantilla):

---
ID: PBI-0001
Title: Verificar database
Status: Proposed | Accepted | In Progress | Done
Priority: P0 | P1 | P2
Owner: @usuario
Estimate: 3d
Created: 2026-01-18
Tags: db, infra
---

## Descripción
Descripción corta del objetivo del PBI.

## Acceptance Criteria
- [ ] Criterio 1
- [ ] Criterio 2

## Definition of Done
- [ ] Código revisado
- [ ] Tests añadidos/actualizados
- [ ] Documentación actualizada (`.github/plans/tasks`)

## Notas/Tareas
- Paso 1: ...
- Paso 2: ...

Ejemplo de uso en título: `PBI-0001 | Verificar database | Agreed |` — esto puede usarse en tablas de seguimiento o en issues.

Recomendación: usar este repositorio de Markdown como fuente de verdad para priorizar y pasar luego a Issues/Boards si se requiere trazabilidad CI/CD.
