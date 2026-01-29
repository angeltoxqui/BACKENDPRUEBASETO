"""
SETOI API
Backend principal de la aplicación SETOI.

Nota: el proyecto corre con `--app-dir backend` y los imports canónicos son `app.*`.
Evita importar `backend.*` en el código de aplicación.
"""

# Standard library imports - usamos try para detectar errores de entorno temprano
try:
    from contextlib import asynccontextmanager
    import json
    import os
    import logging
except ImportError:
    raise ImportError(
        "Error importing standard library modules. "
        "Asegúrate de que tu entorno de Python esté correctamente configurado."
    )

try:
    from backend.app.core.middleware.tenant import TenantMiddleware
    from backend.app.models.superadmin import SuperAdmin  # noqa: F401
    from backend.app.models.tenant import Tenant  # noqa: F401
    from backend.app.routers import api_router
    from backend.app.core.config import get_settings as _get_settings_runtime
    from backend.app.core.security.jwks import JWKSManager
except ImportError:
    raise ImportError(
        "Error importing backend modules. "
        "Asegúrate de que todas las dependencias del proyecto esten configuradas."
    )

try:
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from starlette.middleware.trustedhost import TrustedHostMiddleware
except ImportError:
    raise ImportError(
        "Error importing FastAPI modules. "
        "Asegúrate de que FastAPI y Starlette estén instalados en el entorno."
    )


def _to_list(value):
    """
    Convierte una entrada en una lista de strings.
    Acepta entradas de tipo str (CSV o JSON), listas, tuplas o None.
    Parameters:
        value (str | Iterable | None): Entrada a convertir.
    Returns:
        list[str]: Lista de strings resultante.

    """
    if not value:
        return []

    if isinstance(value, str):
        string = value.strip()
        # Intentar parsear como JSON
        if string.startswith("[") or string.startswith("{"):
            try:
                parsed = json.loads(string)
                if isinstance(parsed, list):
                    return [str(elem).strip() for elem in parsed if elem is not None]
                if isinstance(parsed, dict):
                    return [
                        str(val).strip() for val in parsed.values() if val is not None
                    ]
            except Exception:
                logging.getLogger("uvicorn.error").debug(
                    f"Error parsing JSON: {string}"
                )
        # Tratar como CSV
        return [elem.strip() for elem in string.split(",") if elem.strip()]

    return list(value)


try:
    _settings = _get_settings_runtime()
    cors_origins = _to_list(getattr(_settings, "CORS_ORIGINS", None)) or [
        "http://localhost:3000"
    ]
    allowed_hosts = _to_list(getattr(_settings, "ALLOWED_HOSTS", None)) or [
        "localhost",
        "127.0.0.1",
    ]
except Exception:
    logging.getLogger("uvicorn.error").warning(
        "Settings validation failed; using default CORS/hosts"
    )
    cors_origins = ["http://localhost:3000"]
    allowed_hosts = ["localhost", "127.0.0.1"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Context manager para el ciclo de vida de la aplicación FastAPI.
    Configura routers y JWKSManager al inicio.
    Yields:
        None
    Returns:
        None

    """

    # Startup: configurar routers
    app.include_router(api_router)
    # Configure JWKSManager at startup if SUPABASE_JWKS_URL is present
    try:
        jwks_url = getattr(_settings, "SUPABASE_JWKS_URL", None)
        jwks_ttl = getattr(_settings, "JWKS_CACHE_TTL", None)

        if jwks_url:
            logging.getLogger("uvicorn.error").info(
                "Configuring JWKSManager from SUPABASE_JWKS_URL"
            )
            app_jwks = JWKSManager(jwks_url, ttl=jwks_ttl or 300)
            # Assign to package-level symbol so deps can reference it at runtime
            import importlib

            pkg = importlib.import_module("backend.app.core.security")
            setattr(pkg, "jwks_manager", app_jwks)

        if not jwks_url:
            logging.getLogger("uvicorn.error").info(
                "SUPABASE_JWKS_URL not set; skipping JWKSManager configuration"
            )

        if not cors_origins:
            logging.getLogger("uvicorn.error").info(
                "CORS_ORIGINS not set; using default origins"
            )
        if not allowed_hosts:
            logging.getLogger("uvicorn.error").info(
                "ALLOWED_HOSTS not set; using default hosts"
            )
        if not jwks_ttl:
            logging.getLogger("uvicorn.error").info(
                "JWKS_CACHE_TTL not set; using default TTL"
            )

    except Exception:
        logging.getLogger("uvicorn.error").debug(
            "JWKSManager not configured at startup"
        )
        print("JWKSManager not configured at startup")
    yield
    # Shutdown: cleanup si es necesario


app = FastAPI(
    title="SETOI API - RootWave",
    version="1.0.0",
    lifespan=lifespan,
)

# Add testserver to allowed_hosts for testing
if "testserver" not in allowed_hosts:
    allowed_hosts.append("testserver")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=bool(
        os.environ.get("CORS_ALLOW_CREDENTIALS", "1") in {"1", "true", "True"}
    ),
    allow_methods=(
        os.environ.get("CORS_ALLOW_METHODS") or "GET,POST,PUT,DELETE,OPTIONS"
    ).split(","),
    allow_headers=(os.environ.get("CORS_ALLOW_HEADERS") or "*").split(","),
)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

# Add TenantMiddleware (constructor is now lazy and won't call get_settings at import)
app.add_middleware(TenantMiddleware)


# routers are configured at startup in `lifespan`


@app.get("/health")
def health_check():
    """
    Punto de salud simple para monitoreo externo.
    Returns:
        dict: Estado de salud simple(json).
    """
    return {"status": "healthy"}
