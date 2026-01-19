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

Ejemplo de uso en título: `PBI-0001 | Verificar database | Agreed |` — esto puede usarse en tablas de seguimiento o en issues.
Recomendación: usar este repositorio de Markdown como fuente de verdad para priorizar y pasar luego a Issues/Boards si se requiere trazabilidad CI/CD.

## Notas recientes

- `PBI-0007` (Configurar Alembic para migraciones por schema) fue marcado como **Done** y los cambios aplicados al repositorio (`backend/alembic/env.py`, `backend/scripts/apply_migrations_per_schema.py`, `openmemory.md`).


## Obligaciones al crear una PBI

- Añadir enlace al plan/épica que motiva la PBI (por ejemplo: `.github/plans/supabase-endpoints-plan.md` o `.github/plans/general-plan.instructions.md`).
- Si la PBI corrige un hallazgo documentado en `openmemory.md`, indicar la ruta relativa del archivo en la sección "Notas" de la PBI.
- Incluir pasos reproducibles y comandos para verificar (ej. `docker compose up -d --build`, `pytest -q`).

## Ejemplo mínimo (plantilla rápida)

---
ID: PBI-000X
Title: Título corto
Status: Proposed
Priority: P1
Owner: @usuario
Estimate: 1d
Created: 2026-01-18
Tags: infra, tests
---

## Descripción
- Descripción corta.

## Acceptance Criteria
- [ ] Criterio 1

## Steps
1. Paso 1 (comando/archivo)
2. Paso 2 (comando/archivo)

## Links
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md`
- Memoria relacionada: `openmemory.md`

## Notes
- Añadir commit/PR link cuando se cierre.

---

Usar esta guía para crear PBIs consistentes y enlazables en el repo.

## Cuando los tests fallan: reglas para crear un PBI de corrección de tests

- Antes de editar código: reproducir localmente `uv run manage.py test-all` y guardar salida completa en un gist o archivo de logs.
- Crear una PBI específica para la corrección: usar plantilla mínima y añadir en `Notes` la ruta a `openmemory.md` donde se documentó el fallo (ej. `ValidationError` por `Settings`).
- Incluir en la PBI:
	- Pasos para reproducir (comandos exactos).
	- Parche sugerido(s) (ej. hacer carga perezosa de `Settings`, añadir `.env.test`, fixtures `monkeypatch.setenv`).
	- Criterios de aceptación: `pytest` colecciona y ejecuta, y `uv run manage.py test-all` sale sin errores.
	- Comandos de verificación:

```powershell
uv run manage.py test-all
docker compose down -v
docker compose up -d --build
pytest -m integration -q
```

## Plantilla rápida para PBI de tests

---
ID: PBI-000X
Title: Fix tests: descripción corta
Status: Proposed
Priority: P0
Owner: @usuario
Estimate: 1d
Created: 2026-01-18
Tags: tests, infra
---

## Descripción
- Reproducir y corregir fallo de tests: `<mensaje de error>`.

## Acceptance Criteria
- [ ] `uv run manage.py test-all` colecciona y ejecuta sin errores.

## Steps
1. Reproducir localmente y capturar logs.
2. Aplicar parche mínimo y añadir test que cubra el caso.
3. Ejecutar `uv run manage.py test-all` y documentar resultado.

## Links
- Memoria relacionada: `openmemory.md`
- Plan relacionado: `.github/plans/general-plan.instructions.md`

---

Usar esta plantilla cuando se detecte un fallo en la suite de tests.
