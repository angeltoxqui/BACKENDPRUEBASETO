"""
GastroPOS Pro API - Backend principal con soporte multi-tenant.

Arquitectura:
- Master DB: superadmins + tenants (metadatos)
- Tenant DBs: cada negocio tiene su propia DB
"""

from contextlib import asynccontextmanager
import json
import os

from app.core.config import get_settings
from app.core.middleware.tenant import TenantMiddleware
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
    # Strings: aceptar JSON (p.ej. '["a","b"]' o '{"k":"v"}'), CSV, o formularios
    if isinstance(value, str):
        s = value.strip()
        if s.startswith("[") or s.startswith("{"):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return [str(p).strip() for p in parsed if p is not None]
                if isinstance(parsed, dict):
                    return [str(v).strip() for v in parsed.values() if v is not None]
            except Exception:
                # fallthrough: tratar como CSV
                pass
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
# Permitir el host que TestClient usa por defecto para evitar 400 en tests
if "testserver" not in allowed_hosts:
    allowed_hosts.append("testserver")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

app.add_middleware(TenantMiddleware)

app.include_router(api_router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}
