Backend - Instrucciones y contexto (FastAPI)

Propósito:
- Describir responsabilidades del backend, convenciones y prácticas recomendadas para este proyecto.

Estructura esperada (SaaS multi-tenant):
- `backend/main.py`: arranque de la app, `CORSMiddleware` y `TrustedHostMiddleware`, registro de routers.
- `backend/app/core/config.py`: `Settings` (Pydantic Settings) con variables Supabase/tenant.
- `backend/app/core/middleware/tenant.py`: `TenantMiddleware` (resolver Host → tenant_id y `tenant_schema`).
- `backend/app/database.py`: `get_db()` con ajuste de `search_path` por tenant.
- `backend/app/models/`: modelos ORM por dominio (inventory, orders, tables, users, etc.).
- `backend/app/schemas/`: Pydantic schemas/DTOs.

Buenas prácticas y recomendaciones:
- Configuración: `pydantic-settings` en `config.py`, cargar `.env`, helpers para parsear `TENANT_ORIGINS_JSON` y `TENANT_HOST_MAP_JSON`.
- Routers: organizar por dominio (`super-admin`, `auth`, `inventory`, `products`, `tables`, `orders`, `cashier`), usar `APIRouter` con `prefix` y `tags`.
- Dependencias: `Depends(get_db)`, `get_current_user()` (JWT Supabase, JWKS cache), `get_current_superadmin()`.
- DB por tenant: ajustar `search_path` con `SELECT set_config('search_path', '<schema>,public', true)` al abrir sesión.
- Seguridad: `TrustedHostMiddleware` (hosts del mapa), CORS con unión de `TENANT_ORIGINS_JSON`, TLS en producción.
- Logs: `logging` estructurado, trazas por tenant y usuario.
- Testing: `TestClient`, pruebas de CORS, TrustedHost, tenant routing y autorización.
- Migraciones: Alembic versionado; aplicar a `public` y a cada schema creado por `create_store_tenant`.

Despliegue y CI/CD (futuro):
- `Dockerfile` multistage y `docker-compose` para dev.
- Pipelines: tests, lint (ruff), type-check (pyright/mypy), build & deploy.

Comportamiento del agente respecto al backend:
- Explicar antes de ejecutar; esperar aprobación.
- Proponer parches y pruebas; documentar cambios.
- Usar TODOs para tareas multi-paso; actualizar `docs/CONTEXT.md` y `.github/context/` cuando cambien decisiones.
