"""Shared Supabase auth helpers for integration & e2e tests.

Centralizes login/signup logic so conftest files don't duplicate code.
"""

from __future__ import annotations

import os
from typing import Any

import httpx
import pytest

from backend.app.core.client.edge_client import get_supabase_client


# ---------------------------------------------------------------------------
# Low-level Supabase Auth helpers
# ---------------------------------------------------------------------------


def supabase_auth_login(email: str, password: str) -> dict[str, Any]:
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


def supabase_auth_signup(email: str, password: str) -> dict[str, Any]:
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
# High-level: get-or-create session dict
# ---------------------------------------------------------------------------


def obtain_auth_session(
    email_env: str,
    password_env: str,
    *,
    label: str = "user",
) -> dict[str, str]:
    """Login (or signup+login) and return a normalized session dict.

    Args:
        email_env: Name of the env var holding the email.
        password_env: Name of the env var holding the password.
        label: Human label used in skip messages.

    Returns:
        dict with keys: access_token, refresh_token, user_id, headers
    """
    email = os.environ.get(email_env)
    password = os.environ.get(password_env)
    if not email or not password:
        pytest.skip(f"{email_env} / {password_env} not set")

    try:
        data = supabase_auth_login(email, password)
    except RuntimeError:
        try:
            supabase_auth_signup(email, password)
            data = supabase_auth_login(email, password)
        except RuntimeError as exc:
            pytest.skip(f"Cannot authenticate {label}: {exc}")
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


def ensure_superadmin_seed(
    session: dict[str, str], email_env: str = "TEST_SUPERADMIN_EMAIL"
) -> None:
    """Ensure there is a matching row in public.superadmins for this session.

    This is test-only seed logic used by integration/e2e fixtures so that
    the FastAPI dependency get_current_superadmin() can succeed when using
    a Supabase-authenticated superadmin user.
    """

    user_id = session.get("user_id")
    email = os.environ.get(email_env)
    if not user_id or not email:
        # Nothing to seed; let tests fail with a clear 403 if needed
        return

    try:
        client = get_supabase_client()
        # Idempotent upsert: if the row already exists it will be updated.
        (
            client.from_("superadmins")
            .upsert({"user_id": user_id, "email": email, "is_active": True})
            .execute()
        )
    except Exception:
        # Do not make tests crash during fixture setup; the runtime
        # 403 from get_current_superadmin() will still be visible.
        return
