"""Database configuration con soporte multi-tenant.

Arquitectura:
- Master DB: contiene superadmins y tenants (metadatos)
- Tenant DBs: cada negocio tiene su propia DB con usuarios, productos, etc.
"""

from collections.abc import Generator
from functools import lru_cache

from app.core.config import get_settings
from app.utils.cloudsql import create_cloudsql_engine
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

settings_db = get_settings()

# --- MASTER DATABASE (superadmins + tenants metadata) ---
MASTER_DATABASE_URL = settings_db.MASTER_DATABASE_URL

master_connect_args = {}
if MASTER_DATABASE_URL.startswith("sqlite"):
    master_connect_args = {"check_same_thread": False}

master_engine = create_engine(
    MASTER_DATABASE_URL,
    connect_args=master_connect_args,
)
MasterSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=master_engine,
)


def get_master_db() -> Generator[Session, None, None]:
    """Dependency para obtener sesión de la DB master."""
    db = MasterSessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- TENANT DATABASE (legacy: usa DATABASE_URL por defecto) ---
DATABASE_URL = settings_db.DATABASE_URL

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

if settings_db.GCLOUD_SQL_USE_CONNECTOR:
    engine = create_cloudsql_engine(settings_db)
else:
    engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency para obtener sesión de la DB del tenant actual (legacy)."""
    db = SessionLocal()
    try:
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
