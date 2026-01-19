---
name: add-fastapi-router
description: Guía para agregar endpoints/routers en FastAPI respetando la estructura del repo (APIRouter, prefijo /api/v1, dependencias DB y tests).
---

## Objetivo

Agregar un nuevo router o endpoint de forma consistente con la app actual.

## Estructura actual (fuentes de verdad)

- Entry point: `backend/main.py`
- Router raíz: `backend/app/routers/__init__.py` (prefijo global `/api/v1`)
- Routers por dominio: `backend/app/routers/{public,protected,admin,superadmin}/...`
- Tests: `backend/tests/*` con `TestClient` y overrides de DB

## Checklist para agregar un endpoint

1) Definir el endpoint en el router correcto (público/protegido/admin/superadmin).
2) Si necesitas DB: inyectar sesión con `Depends(get_db)` o `Depends(get_master_db)`.
3) No romper el prefijo `/api/v1` (ya se aplica en `api_router`).
4) Actualizar/crear schemas en `backend/app/schemas/*` si el contrato lo requiere.
5) Agregar tests en `backend/tests/*`.

## Ejemplo (skeleton)

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db

router = APIRouter(prefix="/example", tags=["example"])

@router.get("/ping")
def ping(db: Session = Depends(get_db)):
    return {"ok": True}
```

## Registrar el router

- Si estás creando un nuevo sub-router, inclúyelo en el agregador correspondiente.
- El router raíz se incluye desde `backend/main.py` con:
  - `app.include_router(api_router)`

## Testing mínimo

- Agrega un test que haga request a `/api/v1/...`.
- Si el endpoint usa DB, asegúrate de que los modelos estén importados en `backend/tests/conftest.py` (para `Base.metadata.create_all`).
