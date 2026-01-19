---
name: backend-routers
description: Rules and process for changing API routers under `backend/app/routers`.
---

# Backend Routers Skill

When to use:
- Adding or modifying endpoints, schemas, or router registration in `main.py`.

Procedure:
1. Keep handlers thin; move business logic to `services/` or `core/` modules.
2. Use `Depends` for DB and auth; avoid instantiating settings at import time.
3. Add or update Pydantic schemas in `backend/app/schemas` and keep backwards-compatible JSON contracts where possible.
4. Add TestClient contract tests for new/changed endpoints.
5. Update OpenAPI docs (tags, operation ids) if endpoints change behavior.

Examples:
- Register `router = APIRouter(prefix="/products", tags=["products"])` and write TestClient tests.

Resources:
- FastAPI routers: https://fastapi.tiangolo.com/tutorial/bigger-applications/
