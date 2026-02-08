"""Shared Supabase auth helpers for integration & e2e tests.

Centralizes login/signup logic so conftest files don't duplicate code.
"""

from __future__ import annotations

import os
from typing import Any

import httpx
import pytest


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
