---
name: repo-dev-and-tests
description: Instrucciones para levantar el backend FastAPI y correr tests en este repo (Windows-friendly). Úsalo cuando el usuario pida cómo ejecutar, depurar o validar el proyecto.
---

## Objetivo

Ejecutar el backend localmente y correr la suite de tests de forma reproducible.

## Requisitos

- Python (el repo apunta a Python >= 3.13 en `pyproject.toml`)
- Windows PowerShell (o terminal equivalente)

## Instalar dependencias

Opción A (recomendada, según `pyproject.toml`):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

Opción B (legacy, según `requirements.txt`):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejecutar la API (dev)

```powershell
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

- Health check: `GET http://localhost:8000/health`
- Swagger/OpenAPI: `http://localhost:8000/docs`

## Variables de entorno mínimas

El `Settings` actual requiere:
- `SECRET_KEY`
- `ALGORITHM`
- `DATABASE_URL`

Además, si corres flujos de superadmin/tenants:
- `MASTER_DATABASE_URL`
- `SUPER_ADMIN_USER`
- `SUPER_ADMIN_PASSWORD`

En tests, estas variables se setean automáticamente en `backend/tests/conftest.py`.

## Correr tests

`pytest.ini` apunta a `backend/tests`.

```powershell
pytest -q
```

Si estás depurando una sola suite:

```powershell
pytest backend\tests\test_health.py -q
```

## Notas para agentes

- No imprimas secretos ni pegues `.env` en logs.
- Si cambias endpoints, actualiza/crea tests en `backend/tests`.
- Evita refactors masivos: preferir PRs pequeños y verificables.
