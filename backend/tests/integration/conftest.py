"""Integration-specific fixtures.

These fixtures require a running Supabase local instance and valid env vars.
Tests that depend on these fixtures will be automatically skipped when
Supabase is not available.

Required env vars:
  SB_LOCAL_URL, SB_LOCAL_SECRET_KEY, SB_LOCAL_ANON_KEY
  TEST_USER_EMAIL, TEST_USER_PASSWORD   (for tenant-scoped auth)
  TEST_TENANT_ID                        (tenant schema, e.g. tenant_000001)
  TEST_SUPERADMIN_EMAIL, TEST_SUPERADMIN_PASSWORD (for superadmin tests)
"""

from __future__ import annotations

import pytest

from backend.tests.utils.supabase_auth import (
    ensure_superadmin_seed,
    obtain_auth_session,
)


# ---------------------------------------------------------------------------
# Auth session fixture — regular test user
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def auth_session(integration_env) -> dict[str, str]:
    """Authenticate as a regular test user and return headers dict.

    Returns:
        dict with keys: access_token, refresh_token, user_id, headers
    """
    return obtain_auth_session(
        "TEST_USER_EMAIL",
        "TEST_USER_PASSWORD",
        label="test user",
    )


# ---------------------------------------------------------------------------
# Tenant-scoped headers (auth + X-Tenant-Id)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def tenant_headers(auth_session, test_tenant_id) -> dict[str, str]:
    """Headers for protected endpoints: Bearer token + X-Tenant-Id."""
    return {
        **auth_session["headers"],
        "X-Tenant-Id": test_tenant_id,
    }


# ---------------------------------------------------------------------------
# Superadmin session
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def superadmin_session(integration_env) -> dict[str, str]:
    """Authenticate as superadmin and return session dict."""
    session = obtain_auth_session(
        "TEST_SUPERADMIN_EMAIL",
        "TEST_SUPERADMIN_PASSWORD",
        label="superadmin",
    )
    ensure_superadmin_seed(session)
    return session


@pytest.fixture(scope="session")
def superadmin_headers(superadmin_session) -> dict[str, str]:
    """Headers for superadmin endpoints (no X-Tenant-Id)."""
    return superadmin_session["headers"]
