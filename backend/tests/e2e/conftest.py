"""E2E fixtures for flow tests.

Includes auth fixtures needed by the full-restaurant-flow test
(superadmin_session, superadmin_headers, auth_session, tenant_headers).
Uses shared helpers from ``backend.tests.utils.supabase_auth``.
"""

from __future__ import annotations

import os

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


# ---------------------------------------------------------------------------
# Optional environment preparation (Supabase roles/users)
# ---------------------------------------------------------------------------


def _is_truthy(value: str | None) -> bool:
    return bool(value) and value.lower() not in {"0", "false", "no"}


@pytest.fixture(scope="session")
def prepare_e2e_environment(integration_env) -> dict[str, str]:
    """Optionally seed reusable Supabase users for E2E runs.

    Controlled via TEST_PREPARE_E2E env var so we only create accounts when
    explicitly requested. Returns metadata (owner email/user id) for fixtures
    that depend on these seeded roles.
    """

    prepared: dict[str, str] = {}
    if not _is_truthy(os.environ.get("TEST_PREPARE_E2E")):
        return prepared

    owner_email = os.environ.get("TEST_E2E_OWNER_EMAIL")
    owner_password = os.environ.get("TEST_E2E_OWNER_PASSWORD")
    if not owner_email or not owner_password:
        pytest.skip(
            "TEST_E2E_OWNER_EMAIL / TEST_E2E_OWNER_PASSWORD must be set when "
            "TEST_PREPARE_E2E is enabled"
        )

    owner_session = obtain_auth_session(
        "TEST_E2E_OWNER_EMAIL",
        "TEST_E2E_OWNER_PASSWORD",
        label="tenant owner seed",
    )
    prepared["owner_email"] = owner_email
    prepared["owner_user_id"] = owner_session.get("user_id", "")
    return prepared


@pytest.fixture(scope="session")
def tenant_owner_email(prepare_e2e_environment) -> str | None:
    """Return the seeded tenant owner email when available."""

    return prepare_e2e_environment.get("owner_email")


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
