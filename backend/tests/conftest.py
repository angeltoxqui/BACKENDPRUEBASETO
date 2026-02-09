"""Root conftest — shared fixtures for all test tiers.

Fixture scopes:
  session  : env defaults, Supabase readiness, test client
  function : per-test helpers

Environment variables (set in .env.local or CI):
  SB_LOCAL_URL           – Supabase local URL (e.g. http://127.0.0.1:54321)
  SB_LOCAL_SECRET_KEY    – service_role key for local Supabase
  SB_LOCAL_ANON_KEY      – anon key for local Supabase
  TEST_USER_EMAIL        – email for test auth user
  TEST_USER_PASSWORD     – password for test auth user
  TEST_TENANT_ID         – tenant schema for tests (e.g. tenant_000001)
  TEST_SUPERADMIN_EMAIL  – superadmin email for E2E tests
  TEST_SUPERADMIN_PASSWORD – superadmin password for E2E tests
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Path setup
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# Load .env.local / .env into os.environ so fixtures that check
# os.environ.get("SB_LOCAL_URL") actually find the value.
# Pydantic Settings loads env files into Settings objects but does NOT
# export them to os.environ — dotenv bridges that gap.
# ---------------------------------------------------------------------------
try:
    from dotenv import load_dotenv

    _env_local = _REPO_ROOT / ".env.local"
    _env_file = _REPO_ROOT / ".env"
    if _env_local.exists():
        load_dotenv(_env_local, override=True)
    if _env_file.exists():
        load_dotenv(_env_file, override=False)  # .env.local wins
except ImportError:  # pragma: no cover
    pass  # python-dotenv not installed; rely on process env
_BACKEND_DIR = _REPO_ROOT / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))


# ---------------------------------------------------------------------------
# Collect ignore list — skip deprecated and old broken test files
# ---------------------------------------------------------------------------
collect_ignore_glob = [
    "_deprecated/*.py",
]


def pytest_ignore_collect(collection_path, config):
    """Ignore deprecated test directories and old broken test files."""
    resolved = Path(collection_path).resolve()
    parent = resolved.parent.name

    # Skip _deprecated directory entirely
    if "_deprecated" in str(resolved):
        return True

    # Skip old broken test files that haven't been deleted yet
    deprecated_files = {
        "test_tenancy.py",
        "test_superadmin.py",
        "test_superadmin_integration.py",
        "test_provisioning.py",
        "test_tables_orders_billing.py",
        "test_db_connections.py",
        "test_qr_upload.py",
        "test_tenant_creation.py",
    }
    if resolved.name in deprecated_files and parent not in {
        "integration",
        "e2e",
        "unit",
    }:
        return True

    return False


# ---------------------------------------------------------------------------
# Session-scoped environment defaults
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def _test_env():
    """Set safe default env vars for test collection / unit tests."""
    defaults = {
        "SECRET_KEY": "test-key",
        "ALGORITHM": "HS256",
        "SUPER_ADMIN_USER": "testadmin",
        "SUPER_ADMIN_PASSWORD": "testpass123",
        "CORS_ORIGINS": '["http://localhost:3000"]',
        "ALLOWED_HOSTS": '["testserver","localhost","127.0.0.1"]',
        "TENANT_HOST_MAP_JSON": "{}",
    }
    for k, v in defaults.items():
        os.environ.setdefault(k, v)


# ---------------------------------------------------------------------------
# Basic FastAPI test client (no auth, no tenant)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def test_client():
    """Raw TestClient for health / smoke tests (no auth)."""
    from backend.main import app
    from fastapi.testclient import TestClient

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ---------------------------------------------------------------------------
# Convert pytest.skip into test failures to surface missing prerequisites
# ---------------------------------------------------------------------------
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.skipped:
        reason = str(rep.longrepr)
        rep.outcome = "failed"
        rep.longrepr = f"SKIP CONVERTED TO FAIL: {reason}"


# ---------------------------------------------------------------------------
# Supabase readiness check (session-scoped)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def supabase_ready():
    """Verify Supabase local is reachable. Skips if not available."""
    import httpx

    sb_url = os.environ.get("SB_LOCAL_URL")
    if not sb_url:
        pytest.skip("SB_LOCAL_URL not set — Supabase local not available")

    try:
        with httpx.Client(timeout=5.0) as client:
            r = client.get(
                f"{sb_url}/rest/v1/",
                headers={
                    "apikey": os.environ.get("SB_LOCAL_ANON_KEY", ""),
                },
            )
            # Any response (even 400) means Supabase is up
            if r.status_code >= 500:
                pytest.skip(f"Supabase local error: {r.status_code}")
    except Exception as exc:
        pytest.skip(f"Cannot reach Supabase local: {exc}")

    return sb_url


# ---------------------------------------------------------------------------
# Integration environment guard
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def integration_env(supabase_ready):
    """Ensure all required env vars for integration tests are present."""
    required = ["SB_LOCAL_URL", "SB_LOCAL_SECRET_KEY", "SB_LOCAL_ANON_KEY"]
    missing = [v for v in required if not os.environ.get(v)]
    if missing:
        pytest.skip(f"Missing env vars for integration: {missing}")

    return {
        "SB_LOCAL_URL": os.environ["SB_LOCAL_URL"],
        "SB_LOCAL_SECRET_KEY": os.environ["SB_LOCAL_SECRET_KEY"],
        "SB_LOCAL_ANON_KEY": os.environ["SB_LOCAL_ANON_KEY"],
    }


# ---------------------------------------------------------------------------
# Integration test client (session-scoped for performance)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def integration_client(integration_env):
    """TestClient wired to the real FastAPI app for integration tests."""
    from backend.main import app
    from fastapi.testclient import TestClient

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


# ---------------------------------------------------------------------------
# Test tenant ID
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def test_tenant_id() -> str:
    """Return the test tenant schema name from env or default."""
    return os.environ.get("TEST_TENANT_ID", "tenant_test")
