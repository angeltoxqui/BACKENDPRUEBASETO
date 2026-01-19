---
ID: PBI-0008
Title: Corregir colección y ejecución de tests (`test-all`)
Status: Done
Priority: P0
Owner: TBD
Estimate: 2d
Created: 2026-01-18
Completed: 2026-01-18
Tags: tests, ci, infra
---

## Descripción
Resolver el error de colección que ocurre al ejecutar `uv run manage.py test-all` causado por la instanciación de `Settings` en tiempo de importación y otros problemas que impidan la ejecución local y en CI.

## Acceptance Criteria
- [x] `uv run manage.py test-all` colecciona y ejecuta sin errores en el entorno de desarrollo (Windows) usando la `.venv` del proyecto.
- [x] `pytest` no falla en la fase de colección por `pydantic.ValidationError` relacionada con `Settings`.
- [x] Documentación añadida: pasos para reproducir y pasos para el desarrollador (añadir `.env.test` o fixtures necesarios).

## Definition of Done
- Parche(s) aplicados y tests rerun exitosamente.
- `openmemory.md` actualizado con la resolución y link al PR.
- Documentación (`docs/tests.md`) actualizada con nota sobre el fix.

## Steps
1. Reproducir el fallo: `uv run manage.py test-all` y guardar output.
2. Aplicar parche mínimo (ej. evitar `get_settings()` en import time). Revisar `backend/app/core/security/jwks.py` y otros módulos que puedan instanciar `Settings` en import.
3. Añadir fixture/`.env.test` para proveer variables mínimas (`SECRET_KEY`, `ALGORITHM`) cuando sea necesario.
4. Ejecutar tests unit y integration relevantes.
5. Documentar en `openmemory.md` y cerrar PBI.

## Resolution

- Fecha: 2026-01-18
- Resumen: Se identificó y corrigió una ambigüedad en `backend/tests/test_tenancy.py` que hacía que la consulta sobre `information_schema` devolviera el schema `tenant_template` en lugar del schema recién creado. El fix desambigua el JOIN entre `table_constraints` y `constraint_column_usage` añadiendo la condición `ccu.constraint_schema = tc.constraint_schema`.
- Result: Tests de `backend/tests/` ejecutados localmente y verdes en el entorno de desarrollo.


## Links
- Memoria: `openmemory.md` (buscar "ValidationError" / "SECRET_KEY" / "ALGORITHM").
- Plan: `.github/plans/general-plan.instructions.md`
