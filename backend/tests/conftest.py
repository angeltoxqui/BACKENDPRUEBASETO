"""
TODO: Revisar las funciones de este modulo
Fixtures y configuración común para tests del backend.
"""

import os
import sys
from pathlib import Path

# from typing import Dict, Any

import pytest


# Ensure `backend/` is importable at collection-time so `import app.*` works.
_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _REPO_ROOT / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))


@pytest.fixture(scope="session", autouse=True)
def _test_env():
    """
    Establece variables de entorno por defecto para tests.
    Estas pueden ser sobreescritas por el entorno de CI o local.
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
    """
    Asegura que el directorio `backend/` esté en sys.path para tests.
    Útil para tests que se ejecutan desde subdirectorios.

    Returns:
        backend path (Path): ruta al directorio backend/
    """
    return _BACKEND_DIR


# Supabase Local Testing Fixtures (for integration tests)
@pytest.fixture(scope="session")
def supabase_ready():
    """
    Verifica que Supabase local esté corriendo antes de tests de integración.
    Si no está disponible, los tests que dependan de esto serán saltados.

    Parameters:
        scope: session
    Returns:
        str: URL base de Supabase local
    """
    import os
    import httpx

    sb_local_url = os.environ.get("SB_LOCAL_URL")
    if not sb_local_url:
        pytest.skip("SB_LOCAL_URL not set - Supabase local not available")

    # Test connectivity
    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.get(f"{sb_local_url}/health")
            if response.status_code not in [200, 404]:  # 404 is OK for health endpoint
                pytest.skip(f"Supabase local not responding: {response.status_code}")
    except Exception as e:
        pytest.skip(f"Cannot connect to Supabase local: {e}")

    return sb_local_url


@pytest.fixture
def integration_env(supabase_ready):
    """
    Asegura que las variables de entorno para integración estén disponibles.

    Parameters:
        supabase_ready: fixture que verifica Supabase local esté corriendo.
    Returns:
        dict: variables de entorno necesarias para integración
    """
    required_vars = ["SB_LOCAL_URL", "SB_LOCAL_SECRET_KEY"]
    missing = [var for var in required_vars if not os.environ.get(var)]
    if missing:
        pytest.skip(f"Missing required env vars for integration tests: {missing}")

    return {
        "SB_LOCAL_URL": os.environ["SB_LOCAL_URL"],
        "SB_LOCAL_SECRET_KEY": os.environ["SB_LOCAL_SECRET_KEY"],
    }


# FastAPI Test Client for Integration
@pytest.fixture
def integration_test_client(integration_env):
    """
    FastAPI test client for integration tests.
    Uses TestClient for better compatibility.
    """
    from backend.main import app
    from fastapi.testclient import TestClient

    return TestClient(app)


def pytest_ignore_collect(collection_path):
    """
    Evita la recolección de tests en este archivo.
    Parameters:
        collection_path (str): ruta del archivo siendo recolectado
    Returns:
        bool: True si debe ser ignorado, False en caso contrario
    """
    try:
        from pathlib import Path

        target = Path(__file__).resolve().parent / "test_superadmin.py"
        return Path(collection_path).resolve() == target
    except Exception:
        return False
