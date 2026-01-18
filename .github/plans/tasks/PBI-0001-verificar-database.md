---
ID: PBI-0001
Title: Verificar database
Status: Proposed
Priority: P0
Owner: TBD
Estimate: 2d
Created: 2026-01-18
Tags: db, tests, infra
---

## Descripción
Verificar que los scripts de inicialización en `backend/tests/db_init` sean compatibles con Postgres 15 y que el contenedor `db_local` pueda inicializar correctamente.

## Acceptance Criteria
- [ ] `docker compose up` inicializa sin errores relacionados a parámetros incompatibles (ej. `transaction_timeout`).
- [ ] Scripts condicionales para roles inexistentes (ej. `cloudsqlsuperuser`) no fallan.
- [ ] Documentación en `.github/plans/tasks/task.md` con pasos y responsables.

## Definition of Done
- [ ] Cambios aplicados en SQL y verificados localmente (o en CI de integración).
- [ ] Tests/fixture de integración ajustados si aplica.
- [ ] `openmemory.md` actualizado con la decisión.

## Notas
- Se aplicó inicialmente la eliminación de `SET transaction_timeout = 0;` para compatibilidad con PG15.
