"""Database configuration con soporte multi-tenant.

Notas principales:
- `MASTER_DATABASE_URL` (opcional): BD principal que contiene metadata global
    (p.ej. `public.tenants`, `public.superadmins`). Esta conexión se carga
    perezosamente porque en entornos de test puede no estar configurada.
- `DATABASE_URL`: en algunos despliegues apunta a Supabase/Postgres, pero
    NO es obligatorio usar acceso SQL directo. En arquitecturas seguras y
    gestionadas se recomienda interactuar con Supabase a través de sus
    APIs (PostgREST / RPC / Storage / Auth) en lugar de exponer una
    conexión de base de datos directa desde el backend.

Motivación y buenas prácticas (resumen):
- Prefiere llamadas a la API de Supabase cuando sea posible:
    - Use `/rest/v1/...` para CRUD (PostgREST), y `/rpc/<fn>` para lógica
        compleja ejecutada en el servidor (RPC).
    - Para operaciones sobre esquemas específicos use los headers
        `Accept-Profile` (lectura) y `Content-Profile` (escritura).
    - Use la `service_role` key para operaciones administrativas desde el
        backend (crear owners, invocar RPC privilegiadas), nunca en el cliente.
- Beneficios: menor superficie de ataque, RLS consistente, uso de
    funciones RPC para lógica compleja y control de egress/quotas.

Arquitectura:
- Master DB: metadata global (si está configurada).
- Supabase (opcional): puede ser usado vía API o conexión directa,
    según requisitos operativos.
"""

from collections.abc import Generator
from functools import lru_cache

from backend.app.core.config import get_settings
from backend.app.utils.cloudsql import create_cloudsql_engine
from sqlalchemy import create_engine
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from fastapi import Request

# NOTE: Do NOT call `get_settings()` at module import time. Some test
# environments don't provide required settings (SECRET_KEY, ALGORITHM),
# and instantiating Settings during import breaks pytest collection.
# Use the getters below which call `get_settings()` lazily at runtime.


@lru_cache(maxsize=1)
def _get_master_engine() -> Engine | None:
    settings = get_settings()
    if not getattr(settings, "MASTER_DATABASE_URL", None):
        return None
    master_db_url = settings.MASTER_DATABASE_URL
    assert master_db_url is not None
    master_connect_args = {}
    if master_db_url.startswith("sqlite"):
        master_connect_args = {"check_same_thread": False}
    return create_engine(master_db_url, connect_args=master_connect_args)


def get_master_db() -> Generator[Session, None, None]:
    """Dependency para obtener sesión de la DB master.

    Lanza `RuntimeError` si `MASTER_DATABASE_URL` no está configurada.
    Esto evita errores en el collector de pytest cuando las pruebas no
    proveen una DB master.
    """
    engine = _get_master_engine()
    if engine is None:
        raise RuntimeError("MASTER_DATABASE_URL is not configured")
    MasterSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = MasterSessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- TENANT DATABASE (legacy: DATABASE_URL o endpoints Supabase) ---
# DATABASE_URL may be omitted when the project uses Supabase APIs
# (PostgREST/RPC). Engines/sessionmakers are created lazily and will query
# `get_settings()` at runtime so tests that don't provide DB settings won't
# fail during import.


@lru_cache(maxsize=1)
def _get_default_engine() -> Engine | None:
    settings = get_settings()
    default_db = getattr(settings, "DATABASE_URL", None)
    if not default_db:
        return None
    connect_args = {}
    if default_db.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    if getattr(settings, "GCLOUD_SQL_USE_CONNECTOR", False):
        return create_cloudsql_engine(settings)
    return create_engine(default_db, connect_args=connect_args)


@lru_cache(maxsize=1)
def _get_default_sessionmaker() -> sessionmaker | None:
    engine = _get_default_engine()
    if engine is None:
        return None
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db(request: Request) -> Generator[Session, None, None]:
    def _apply_search_path(session: Session, tenant_schema: str) -> None:
        session.execute(
            text("SELECT set_config('search_path', :sp, true)"),
            {"sp": f"{tenant_schema},public"},
        )
        session.commit()

    SessionLocal = _get_default_sessionmaker()
    if SessionLocal is None:
        raise RuntimeError(
            "DATABASE_URL is not configured. Use Supabase endpoints"
            " (PostgREST/RPC) or set DATABASE_URL for direct DB access."
        )
    db = SessionLocal()
    tenant_schema = getattr(request.state, "tenant_schema", None)
    try:
        if tenant_schema:
            _apply_search_path(db, tenant_schema)
        yield db
    finally:
        db.close()


# --- DYNAMIC TENANT DATABASE ---
@lru_cache(maxsize=32)
def _get_tenant_engine(db_url: str) -> Engine:
    """Cachear engines de tenants para reutilización."""
    conn_args = {}
    if db_url.startswith("sqlite"):
        conn_args = {"check_same_thread": False}
    return create_engine(db_url, connect_args=conn_args)


def get_tenant_db(db_url: str) -> Generator[Session, None, None]:
    """Obtener sesión para un tenant específico dado su db_url."""
    tenant_engine = _get_tenant_engine(db_url)
    TenantSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=tenant_engine,
    )
    db = TenantSession()
    try:
        yield db
    finally:
        db.close()


# Expose `master_engine` for compatibility with modules that import it
# (e.g., `backend/main.py` may call `_get_master_engine()` directly).
# Do NOT call `_get_master_engine()` here to avoid instantiating Settings
# at import time in test environments.
master_engine = None
