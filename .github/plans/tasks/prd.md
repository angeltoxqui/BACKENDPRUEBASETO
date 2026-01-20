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

## How this repo uses PBIs

- PBIs viven en `.github/plans/tasks/` y deben referenciar el plan/épica que motiva la tarea (por ejemplo: `.github/plans/supabase-endpoints-plan.md` o `.github/plans/general-plan.instructions.md`).
- Cada PBI que resuelva un bloqueo documentado en `openmemory.md` debe indicar la ruta relativa a la memoria en su sección "Notas".
- Flujo mínimo para una PBI: `Proposed -> Accepted -> In Progress -> Done`.

## First PBIs (bootstrapped from plans)

- `PBI-0001`: Verificar database y compatibilidad de scripts de inicialización con Postgres local (PG15/PG17). Ver: `.github/plans/tasks/PBI-0001-verificar-database.md`.
## Current PBIs

- `PBI-0001` (COMPLETED): Verificar database y compatibilidad de scripts de inicialización con Postgres local (PG15/PG17). Ver: `.github/plans/tasks/PBI-0001-verificar-database.md`.
- `PBI-0002`: Implementar JWKSManager y dependencias de seguridad (`.github/plans/tasks/PBI-0002-implement-jwks-security.md`).
- `PBI-0003`: Implementar TenantMiddleware y asegurar `search_path` (`.github/plans/tasks/PBI-0003-tenant-middleware-searchpath.md`).
 - `PBI-0002` (COMPLETED): Implementar JWKSManager y dependencias de seguridad (`.github/plans/tasks/PBI-0002-implement-jwks-security.md`).
 - `PBI-0003` (COMPLETED): Implementar TenantMiddleware y asegurar `search_path` (`.github/plans/tasks/PBI-0003-tenant-middleware-searchpath.md`).
- `PBI-0004`: Endpoint provisioning `/api/super-admin/stores` (`.github/plans/tasks/PBI-0004-provisioning-endpoint.md`).
 - `PBI-0004` (COMPLETED): Endpoint provisioning `/api/super-admin/stores` (`.github/plans/tasks/PBI-0004-provisioning-endpoint.md`).
- `PBI-0005`: QR generation + Employee login (`.github/plans/tasks/PBI-0005-qr-employee-login.md`).
 - `PBI-0005`: QR generation + Employee login (`.github/plans/tasks/PBI-0005-qr-employee-login.md`).
	- **Estado (2026-01-18):** Unit test para subida de QR (BytesIO) añadido y pasado localmente usando mock de Supabase. La generación de QR y la normalización de `BytesIO` a `bytes` están implementadas en `backend/app/services/qr.py`. El endpoint `POST /api/auth/login-qr` sigue pendiente (implementación e integración).
- `PBI-0006`: Refactor routers y skeleton para Core APIs (`.github/plans/tasks/PBI-0006-refactor-routers-core-apis.md`).
- `PBI-0007` (COMPLETED): Configurar Alembic para migraciones por schema (`.github/plans/tasks/PBI-0007-alembic-schema-migrations.md`).
- `PBI-0009` (Proposed): Preparar despliegue a producción - Epic (`.github/plans/tasks/PBI-0009-prod-readiness-epic.md`).
- `PBI-0010` (Proposed): Preparar para subir a producción (`.github/plans/tasks/PBI-0010-prepare-prod-deploy.md`).
 - `PBI-0011` (Proposed): Verificar DB Supabase y despliegue en Railway (Cloud SQL fallback) (`.github/plans/tasks/PBI-0011-verify-supabase-cloudsql-structure.md`).
- `PBI-0012` (Proposed): Crear instructivo de acceso a endpoints para el frontend (`.github/plans/tasks/PBI-0012-docs-frontend-endpoints.md`).
- `PBI-0013` (Proposed): Verificar DB y APIs con Supabase CLI (`.github/plans/tasks/PBI-0013-verify-with-supabase-cli.md`).
- `PBI-0014` (Proposed): Verificar con gcloud CLI y organizar DB para producción (`.github/plans/tasks/PBI-0014-verify-gcloud-cli-and-organize.md`).
 - `PBI-0015` (Proposed): Incluir skills para despliegue con Railway y tareas de conexión (`.github/plans/tasks/PBI-0015-cloud-sql-skills.md`).
 - `PBI-0016` (Proposed): Evaluar soporte MCP para Railway/DB deploys (migración y CI) (`.github/plans/tasks/PBI-0016-find-mcp-for-cloudsql.md`).

### PBI urgente: tests

- `PBI-0008` (Proposed): Corregir la colección de tests y asegurar `uv run manage.py test-all` pasa en local y CI. Incluye: evitar instanciación de `Settings` en import time, fixtures de test para envs, y documentación de `.env.test` si procede.
	- Ruta propuesta: `.github/plans/tasks/PBI-0008-fix-tests-collection.md` (crear cuando se acepte).
 - `PBI-0008` (Proposed): Corregir la colección de tests y asegurar `uv run manage.py test-all` pasa en local y CI. Incluye: evitar instanciación de `Settings` en import time, fixtures de test para envs, y documentación de `.env.test` si procede.
	- **Nota (2026-01-18):** Se aplicó una corrección puntual para permitir tests unitarios de QR (mocking del cliente Supabase). Queda pendiente la revisión global de la carga de `Settings` en tiempo de import para evitar ValidationError durante la colección de pytest.
	- Ruta propuesta: `.github/plans/tasks/PBI-0008-fix-tests-collection.md` (crear cuando se acepte).

## Acceptance for the PRD

- Mantener este archivo actualizado. Cada cambio relevante en la gestión de PBIs debe reflejarse aquí y en `openmemory.md`.
