"""E2E fixtures for flow tests.

Includes auth fixtures needed by the full-restaurant-flow test
(superadmin_session, superadmin_headers, auth_session, tenant_headers).
Uses shared helpers from ``backend.tests.utils.supabase_auth``.
"""

from __future__ import annotations

import pytest

from backend.tests.utils.supabase_auth import obtain_auth_session


# ---------------------------------------------------------------------------
# Auth session fixture — regular test user
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def auth_session(integration_env) -> dict[str, str]:
    """Authenticate as a regular test user and return headers dict."""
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
# Superadmin auth fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def superadmin_session(integration_env) -> dict[str, str]:
    """Authenticate as superadmin and return session dict."""
    return obtain_auth_session(
        "TEST_SUPERADMIN_EMAIL",
        "TEST_SUPERADMIN_PASSWORD",
        label="superadmin",
    )


@pytest.fixture(scope="session")
def superadmin_headers(superadmin_session) -> dict[str, str]:
    """Headers for superadmin endpoints (no X-Tenant-Id)."""
    return superadmin_session["headers"]


# ---------------------------------------------------------------------------
# Flow state
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def flow_state():
    """Mutable dict shared across test methods in order.

    Stores IDs created during the flow so subsequent steps can reference them.
    Keys populated during the flow:
      - store_tenant_id
      - supply_id, product_id, table_id
      - order_id
      - user_id
    """
    return {}
