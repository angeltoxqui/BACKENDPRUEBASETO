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

## Steps / Plan de trabajo

1. Revisar `backend/tests/db_init/01_schema.sql` y aplicar parches condicionales para:
	- Eliminar o condicionar `SET transaction_timeout = 0;`.
	- Reemplazar `GRANT ALL ON SCHEMA public TO cloudsqlsuperuser;` por un bloque `DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='cloudsqlsuperuser') THEN EXECUTE 'GRANT ALL ON SCHEMA public TO cloudsqlsuperuser'; END IF; END $$;`.
2. Ejecutar localmente (recrear volúmenes si procede):

```powershell
docker compose down -v
docker compose up -d --build
```

3. Ejecutar suite de tests de integración:

```powershell
pytest -m integration -q
```

4. Si aparecen fallos por `Settings` en tiempo de importación (Pydantic ValidationError), aplicar uno de los siguientes caminos:
	- Añadir `.env.test` o usar `SETTINGS_ENV_FILE` en entorno de CI para proveer variables mínimas de test (ej. `SECRET_KEY`, `ALGORITHM`).
	- Hacer la carga de `Settings` perezosa y usar fixtures en tests que seteen `env` antes de importar módulos que validan `Settings`.

5. Actualizar `openmemory.md` con la decisión tomada y referenciar este PBI: `.github/plans/tasks/PBI-0001-verificar-database.md`.

## Links y contexto
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md` (provisioning, tenancy)
- Plan general: `.github/plans/general-plan.instructions.md`
- Memoria relacionada: `openmemory.md` (busqueda: "transaction_timeout", "cloudsqlsuperuser", "ValidationError Settings")

## Next step
- Este PBI se marca como la próxima tarea prioritaria: solucionar los errores de tests y compatibilizar los scripts de inicialización.
