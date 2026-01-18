---
name: SETOI - Tasks PRD
description: Product Requirements Document para gestión de PBIs y tareas del plan.
status: draft
created: 2026-01-18
---

# PRD — Gestión de PBIs y Tasks

## Executive Summary
Este documento describe el uso de PBIs (Product Backlog Items) para organizar trabajo, priorizar y trazar entregables en el proyecto SETOI. Los PBIs vivirán en `.github/plans/tasks` como markdown y servirán de fuente de verdad antes de crear issues o sprints en una herramienta de tablero.

## Objetivos
- Trazabilidad: cada PBI tiene ID, prioridad y criterios de aceptación.
- Reproducibilidad: scripts/decision notes junto al PBI.
- Visibilidad: PRD y tasks en repo para revisión y auditoría.

## Scope
- Crear plantillas PBI en `.github/plans/tasks`.
- Mantener `task.md` como guía de uso.
- Registrar PRD en `.github/plans/tasks/prd.md`.

## Success Metrics
- 80% de PBIs con DoD completo antes de cerrar.
- CI de integración verde para PBIs de infra.

## Process
- Crear PBI → asignar owner → acordar prioridad → ejecutar → crear PR con referencia `PBI-xxxx`.
