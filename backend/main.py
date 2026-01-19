"""
GastroPOS Pro API - Backend principal con soporte multi-tenant.

Arquitectura:
- Master DB: superadmins + tenants (metadatos)
- Tenant DBs: cada negocio tiene su propia DB
"""

from contextlib import asynccontextmanager
import json
import os

from app.core.middleware.tenant import TenantMiddleware
from app.database import _get_master_engine
from app.models.base import Base
from app.models.superadmin import SuperAdmin  # noqa: F401
from app.models.tenant import Tenant  # noqa: F401

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
import logging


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
    # Load settings at runtime to avoid import-time validation side-effects.
    from app.core.config import get_settings as _get_settings_runtime

    settings = _get_settings_runtime()

    # Configure CORS and TrustedHost middlewares using runtime settings.
    def _to_list_local(value):
        if not value:
            return []
        if isinstance(value, str):
            s = value.strip()
            if s.startswith("[") or s.startswith("{"):
                try:
                    parsed = json.loads(s)
                    if isinstance(parsed, list):
                        return [str(p).strip() for p in parsed if p is not None]
                    if isinstance(parsed, dict):
                        return [
                            str(v).strip() for v in parsed.values() if v is not None
                        ]
                except Exception:
                    pass
            return [p.strip() for p in value.split(",") if p.strip()]
        return list(value)

    cors_origins = _to_list_local(getattr(settings, "CORS_ORIGINS", [])) or [
        "http://localhost:3000"
    ]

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

    allowed_hosts = _to_list_local(getattr(settings, "ALLOWED_HOSTS", [])) or [
        "localhost",
        "127.0.0.1",
    ]
    if "testserver" not in allowed_hosts:
        allowed_hosts.append("testserver")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

    # Register TenantMiddleware and routers at runtime to avoid importing
    # router modules (which may call get_settings()) during static checks.
    app.add_middleware(TenantMiddleware)

    # Import and include routers now that settings are loaded.
    from app.routers import api_router

    app.include_router(api_router)
    # Configure JWKSManager at startup if SUPABASE_JWKS_URL is present
    try:
        from app.core.config import get_settings as _get_settings_runtime

        _settings = _get_settings_runtime()
        jwks_url = getattr(_settings, "SUPABASE_JWKS_URL", None)
        jwks_ttl = getattr(_settings, "JWKS_CACHE_TTL", None)
        if jwks_url:
            from app.core.security.jwks import JWKSManager

            logging.getLogger("uvicorn.error").info(
                "Configuring JWKSManager from SUPABASE_JWKS_URL"
            )
            app_jwks = JWKSManager(jwks_url, ttl=jwks_ttl or 300)
            # Assign to package-level symbol so deps can reference it at runtime
            import importlib

            pkg = importlib.import_module("app.core.security")
            setattr(pkg, "jwks_manager", app_jwks)
    except Exception:
        # Do not fail startup if JWKS cannot be configured; protected endpoints
        # will return 503/401 as appropriate. Log debug for visibility.
        logging.getLogger("uvicorn.error").debug(
            "JWKSManager not configured at startup"
        )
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


app = FastAPI(
    title="GastroPOS Pro API - RootWave",
    version="1.0.0",
    lifespan=lifespan,
)

# routers and middlewares are configured at startup in `lifespan`


@app.get("/health")
def health_check():
    return {"status": "healthy"}
