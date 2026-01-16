"""
GastroPOS Pro API - Backend principal con soporte multi-tenant.

Arquitectura:
- Master DB: superadmins + tenants (metadatos)
- Tenant DBs: cada negocio tiene su propia DB
"""

from contextlib import asynccontextmanager
import os

from app.core.config import get_settings
from app.database import _get_master_engine
from app.models.base import Base
from app.models.superadmin import SuperAdmin  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401
from app.routers import api_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown events para la aplicación."""
    # Startup: NO crear tablas automáticamente por defecto.
    # Esto evita efectos colaterales (p.ej. conexión a Supabase) en tests y despliegues.
    # Usa Alembic (`python manage.py migrate`) para administrar el schema.
    auto_create = os.getenv("AUTO_CREATE_TABLES", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    if auto_create:
        master_engine = _get_master_engine()
        if master_engine is not None:
            Base.metadata.create_all(bind=master_engine)
    yield
    # Shutdown: cleanup si es necesario


def _to_list(value):
    if not value:
        return []
    if isinstance(value, str):
        return [p.strip() for p in value.split(",") if p.strip()]
    return list(value)


cors_origins = _to_list(settings.CORS_ORIGINS) or ["http://localhost:3000"]

app = FastAPI(
    title="GastroPOS Pro API - RootWave",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=bool(getattr(settings, "CORS_ALLOW_CREDENTIALS", True)),
    allow_methods=getattr(
        settings,
        "CORS_ALLOW_METHODS",
        ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    ),
    allow_headers=getattr(settings, "CORS_ALLOW_HEADERS", ["*"]),
)

allowed_hosts = _to_list(getattr(settings, "ALLOWED_HOSTS", [])) or [
    "localhost",
    "127.0.0.1",
]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

app.include_router(api_router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}
