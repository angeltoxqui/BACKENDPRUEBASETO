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
