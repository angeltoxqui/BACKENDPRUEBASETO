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

import os
from typing import Any

import httpx
import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _supabase_auth_login(email: str, password: str) -> dict[str, Any]:
    """Authenticate against Supabase Auth and return token data.

    Returns dict with 'access_token', 'refresh_token', 'user' keys.
    Raises RuntimeError on failure.
    """
    sb_url = os.environ["SB_LOCAL_URL"]
    anon_key = os.environ["SB_LOCAL_ANON_KEY"]

    with httpx.Client(timeout=10.0) as client:
        r = client.post(
            f"{sb_url}/auth/v1/token?grant_type=password",
            json={"email": email, "password": password},
            headers={
                "apikey": anon_key,
                "Content-Type": "application/json",
            },
        )
        if r.status_code != 200:
            raise RuntimeError(
                f"Supabase auth login failed ({r.status_code}): {r.text}"
            )
        return r.json()


def _supabase_auth_signup(email: str, password: str) -> dict[str, Any]:
    """Register a new user in Supabase Auth. Returns token data."""
    sb_url = os.environ["SB_LOCAL_URL"]
    anon_key = os.environ["SB_LOCAL_ANON_KEY"]

    with httpx.Client(timeout=10.0) as client:
        r = client.post(
            f"{sb_url}/auth/v1/signup",
            json={"email": email, "password": password},
            headers={
                "apikey": anon_key,
                "Content-Type": "application/json",
            },
        )
        if r.status_code not in {200, 201}:
            raise RuntimeError(
                f"Supabase auth signup failed ({r.status_code}): {r.text}"
            )
        return r.json()


# ---------------------------------------------------------------------------
# Auth session fixture — returns Bearer token for a regular test user
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def auth_session(integration_env) -> dict[str, str]:
    """Authenticate as a regular test user and return headers dict.

    Returns:
        dict with keys: access_token, refresh_token, user_id, headers
        'headers' = {"Authorization": "Bearer ...", "Content-Type": "application/json"}
    """
    email = os.environ.get("TEST_USER_EMAIL")
    password = os.environ.get("TEST_USER_PASSWORD")
    if not email or not password:
        pytest.skip("TEST_USER_EMAIL / TEST_USER_PASSWORD not set")

    try:
        data = _supabase_auth_login(email, password)
    except RuntimeError:
        # Try signup first, then login
        try:
            _supabase_auth_signup(email, password)
            data = _supabase_auth_login(email, password)
        except RuntimeError as exc:
            pytest.skip(f"Cannot authenticate test user: {exc}")
            return {}  # unreachable

    token = data["access_token"]
    return {
        "access_token": token,
        "refresh_token": data.get("refresh_token", ""),
        "user_id": data.get("user", {}).get("id", ""),
        "headers": {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    }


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
    """Authenticate as superadmin and return headers dict.

    Returns same shape as auth_session.
    """
    email = os.environ.get("TEST_SUPERADMIN_EMAIL")
    password = os.environ.get("TEST_SUPERADMIN_PASSWORD")
    if not email or not password:
        pytest.skip("TEST_SUPERADMIN_EMAIL / TEST_SUPERADMIN_PASSWORD not set")

    try:
        data = _supabase_auth_login(email, password)
    except RuntimeError as exc:
        pytest.skip(f"Cannot authenticate superadmin: {exc}")
        return {}

    token = data["access_token"]
    return {
        "access_token": token,
        "refresh_token": data.get("refresh_token", ""),
        "user_id": data.get("user", {}).get("id", ""),
        "headers": {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    }


@pytest.fixture(scope="session")
def superadmin_headers(superadmin_session) -> dict[str, str]:
    """Headers for superadmin endpoints (no X-Tenant-Id)."""
    return superadmin_session["headers"]
