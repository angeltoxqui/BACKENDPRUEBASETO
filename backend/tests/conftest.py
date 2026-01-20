import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure `backend/` is importable at collection-time so `import app.*` works.
_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _REPO_ROOT / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))


@pytest.fixture(scope="session", autouse=True)
def _test_env():
    """Set env vars required by Settings at import time.

    This runs before importing the FastAPI app in fixtures.
    """

    os.environ.setdefault("SECRET_KEY", "test-key")
    os.environ.setdefault("ALGORITHM", "HS256")

    # SuperAdmin credentials for tests (legacy). Supabase auth se usa en runtime.
    os.environ.setdefault("SUPER_ADMIN_USER", "testadmin")
    os.environ.setdefault("SUPER_ADMIN_PASSWORD", "testpass123")

    # Keep defaults safe and deterministic.
    os.environ.setdefault("CORS_ORIGINS", '["http://localhost:3000"]')
    os.environ.setdefault(
        "ALLOWED_HOSTS",
        '["testserver", "localhost", "127.0.0.1"]',
    )
    os.environ.setdefault("TENANT_HOST_MAP_JSON", "{}")


@pytest.fixture(scope="session")
def _backend_on_path():
    """Ensure `backend/` is on sys.path so `app.*` imports work in tests."""
    return _BACKEND_DIR


@pytest.fixture(scope="session")
def db_engine(_backend_on_path):
    """Create a test database engine and initialize tables."""

    # Import models to register mappings with Base.metadata
    import app.models.inventory  # noqa: F401
    import app.models.tables  # noqa: F401
    import app.models.users  # noqa: F401
    from app.models.base import Base

    database_url = "sqlite+pysqlite:///./test.db"
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture(scope="session")
def master_db_engine(_backend_on_path):
    """Create a master database engine for superadmin/tenant tests."""
    import app.models.superadmin  # noqa: F401
    import app.models.tenant  # noqa: F401
    from app.models.base import Base

    master_url = "sqlite+pysqlite:///./test_master.db"
    engine = create_engine(
        master_url,
        connect_args={"check_same_thread": False},
    )

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture()
def db_session(db_engine):
    SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=db_engine,
    )
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def master_db_session(master_db_engine):
    """Session for master database (superadmin/tenant)."""
    SessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=master_db_engine
    )
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(_backend_on_path, db_engine, master_db_engine):
    """FastAPI TestClient with DB dependency overridden."""

    from app.database import get_db, get_master_db
    from main import app

    SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=db_engine,
    )
    MasterSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=master_db_engine
    )

    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_get_master_db():
        db = MasterSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_master_db] = override_get_master_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()


@pytest.fixture()
def authed_client(client):
    """TestClient autenticado para rutas bajo `protected_router`.

    Overridea `get_current_user` para evitar depender de JWKS/JWT reales.
    """

    from app.core.security.deps import get_current_user
    from main import app

    def override_get_current_user():
        return {"sub": "test-user", "email": "test@example.com"}

    app.dependency_overrides[get_current_user] = override_get_current_user
    try:
        yield client
    finally:
        # Limpieza explícita por claridad; `client` limpiará overrides al final.
        app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture()
def superadmin_claims():
    return {
        "sub": "11111111-1111-1111-1111-111111111111",
        "email": "superadmin@example.com",
    }


@pytest.fixture()
def superadmin_client(client, master_db_session, superadmin_claims):
    """TestClient autenticado como superadmin (Supabase JWT claims)."""

    from app.core.security.deps import get_current_user
    from app.models.superadmin import SuperAdmin
    from main import app

    existing = (
        master_db_session.query(SuperAdmin)
        .filter(SuperAdmin.user_id == superadmin_claims["sub"])
        .first()
    )
    if not existing:
        admin = SuperAdmin(
            user_id=superadmin_claims["sub"],
            email=superadmin_claims.get("email"),
            is_active=True,
        )
        master_db_session.add(admin)
        master_db_session.commit()

    def override_get_current_user():
        return superadmin_claims

    app.dependency_overrides[get_current_user] = override_get_current_user
    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def pytest_ignore_collect(collection_path, config):
    """Ignore the duplicated top-level test_superadmin.py to avoid
    import module name collisions during collection.

    This specifically skips `backend/tests/test_superadmin.py` while
    keeping `backend/tests/superadmin/test_superadmin_integration.py`.
    """
    try:
        from pathlib import Path

        target = Path(__file__).resolve().parent / "test_superadmin.py"
        return Path(collection_path).resolve() == target
    except Exception:
        return False
