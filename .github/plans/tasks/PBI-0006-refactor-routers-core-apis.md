---
ID: PBI-0006
Title: Refactor routers y skeleton para Core APIs
Status: Proposed
Priority: P1
Owner: TBD
Estimate: 3d
Created: 2026-01-18
Tags: api, routers, refactor
---

## Descripción
Refactorizar routers para usar dependencias centralizadas (`get_db()`, `get_current_user()`) y crear skeletons para módulos core: `inventory`, `products`, `orders`, `tables`, `cashier`, `reports` bajo `backend/app/routers/` con prefijo `/api/v1`.

## Acceptance Criteria
- [ ] Cada módulo tiene `router` con rutas básicas (GET/POST/PUT/DELETE) y usa dependencias compartidas.
- [ ] `main.py` registra `api_router = APIRouter(prefix="/api/v1")` y monta los routers.
- [ ] Tests básicos de smoke para cada router que verifiquen rutas registradas (200/401 para endpoints protegidos).

## Correction Plan (updated)

Resumen: restaurar la lógica de negocio existente, consolidarla en archivos por dominio dentro de las capas (`protected`, `public`, `admin`) y eliminar lógica de negocio de `__init__.py`. Asegurar compatibilidad con imports previos mediante shims simples si es necesario. Ejecutar tests y dejar la suite en verde.

Phases:

- Phase 1 — Auditoría (0.5d)
	- Listar todos los routers actuales y localizar dónde vive cada handler (p.ej. `backend/app/routers/inventory/__init__.py`, `backend/app/routers/protected/...`).
	- Detectar archivos con código parcial, stubs o SyntaxError.

- Phase 2 — Convención y decisión (0.25d)
	- Adoptar convención: cada dominio tiene un archivo explícito en la capa correspondiente: `backend/app/routers/protected/inventory.py`, `.../orders.py`, `.../tables.py`. `__init__.py` solo exporta `*` y no contiene handlers.

- Phase 3 — Migración y reparación (1.25d)
	- Para cada dominio:
		1. Si la implementación real está fuera de la capa (`app.routers.inventory`), moverla a `app.routers.protected.inventory.py` (nuevo `.py`), preservando rutas y comportamiento.
		2. Crear un shim ligero para compatibilidad si algún import externo todavía referencia la ubicación antigua (ej: `from app.routers.inventory import router as inventory_router`) — el shim solo debe exponer `router` y no contener lógica.
		3. Eliminar lógica de negocio de `__init__.py` y dejar solo exports/imports.
	- Asegurar que `protected_router.include_router(...)` use los routers finales (no módulos `__init__` con lógica).

- Phase 4 — Tests y validación (0.5d)
	- Ejecutar `pytest -q` y resolver errores sintácticos/import/scope (E999, E402, F821). Reparar fixtures si es necesario (por ejemplo, `authed_client`).
	- Añadir/ajustar smoke tests para cada router y mantener cobertura: endpoints protegidos deben devolver `401/403` sin auth y `200` con override.

- Phase 5 — Finalizar y documentar (0.5d)
	- Commit + PR con descripción clara (qué archivos movidos, qué shims añadidos, por qué). Actualizar `openmemory.md` y este PBI con decisiones.
	- Añadir nota en `CONTRIBUTING.md` / `docs/` con la convención "no lógica en `__init__`, routers por archivo".

## Risks & Mitigations
- Risk: romper imports externos que referencian rutas antiguas. Mitigation: crear shims mínimos que re-exporten el `router` hasta que callers sean actualizados.
- Risk: tests fallando por dependencias de auth/JWKS. Mitigation: usar `authed_client` fixture que overridea `get_current_user` durante la migración y añadir tests que verifiquen el comportamiento sin override.

## Detailed Acceptance Criteria (expanded)
- Cada dominio (`inventory`, `orders`, `tables`, `products`, `cashier`, `reports`) tiene un único archivo `.py` en la capa adecuada (`backend/app/routers/protected/<domain>.py` o `public`/`admin` según contrato).
- No debe haber handlers definidos a nivel de `__init__.py` (solo exports/imports).
- Los tests existentes deben pasar sin modificar la intención (los tests que comprueban lógica de negocio siguen pasando), y los tests de seguridad deben verificar 401/403 correctamente.
- El PR incluye una sección "migration notes" que lista archivos movidos y shims temporales.

## Steps (con comandos sugeridos)
1. Revisar estado actual: `git status` y `git diff`.
2. Ejecutar tests actuales para ver fallos: 
```bash
pytest -q
```
3. Aplicar cambios por dominio (ejemplo para `inventory`):
```bash
# crear archivo protegido
# mover/copy paste handlers de app/routers/inventory/__init__.py a app/routers/protected/inventory.py
# crear shim en app/routers/inventory/__init__.py que haga: from app.routers.protected.inventory import router
```
4. Ejecutar y arreglar tests iterativamente.
5. Commit y PR.

## Owner & Estimate
- Owner: asignar a la persona responsable del refactor (TBD). Si yo lo ejecuto, pedir confirmación para commitear.
- Estimate: 3d (auditoría + corrección + tests + PR) — reusar estimación original.

## References
- FastAPI docs — Bigger Applications (APIRouter patterns)
- openmemory.md (decisiones de arquitectura y testing)


## Definition of Done
- Routers presentes en `backend/app/routers/{inventory,products,orders,tables,cashier,reports}` con archivos `__init__.py` y endpoints mínimos.
- Documentación de contrato en `docs/endpoints_*.md` (resumen).
- `openmemory.md` referenciado.

## Steps
1. Crear skeleton routers en `backend/app/routers/` para cada módulo.
2. Registrar en `backend/main.py` bajo `api_router`.
3. Añadir tests smoke en `backend/tests/`.

## Links
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md` (EndPoints a implementar)
- Memoria relacionada: `openmemory.md`
