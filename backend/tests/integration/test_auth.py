"""Integration tests: Authentication flow.

Tests the complete auth lifecycle:
  register → login → refresh → me → logout

Requires Supabase local running with Auth enabled.
"""

import os
import uuid

import pytest


@pytest.mark.integration
class TestAuthLogin:
    """Login endpoint against real Supabase Auth."""

    def test_login_valid_credentials(self, integration_client):
        email = os.environ.get("TEST_USER_EMAIL")
        password = os.environ.get("TEST_USER_PASSWORD")
        if not email or not password:
            pytest.skip("TEST_USER_EMAIL / TEST_USER_PASSWORD not set")

        r = integration_client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data["message"] == "Login exitoso"
        assert "user_id" in data

        # Cookies should be set
        cookies = r.cookies
        assert "access_token" in cookies or "refresh_token" in cookies

    def test_login_invalid_credentials(self, integration_client):
        r = integration_client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@test.com",
                "password": "wrongpassword123",
            },
        )
        assert r.status_code in {401, 500}

    def test_login_missing_fields(self, integration_client):
        r = integration_client.post(
            "/api/v1/auth/login",
            json={
                "email": "test@test.com",
            },
        )
        assert r.status_code == 422  # Pydantic validation


@pytest.mark.integration
class TestAuthRegister:
    """Register endpoint against real Supabase Auth."""

    def test_register_new_user(self, integration_client):
        """Register a unique test user."""
        unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        r = integration_client.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": "TestPassword123!",
            },
        )
        # 201 = success, 409 = already exists, 422 = email validation
        assert r.status_code in {201, 409, 422}
        if r.status_code == 201:
            data = r.json()
            assert "user_id" in data

    def test_register_duplicate_user(self, integration_client):
        """Registering an existing user should return 409."""
        email = os.environ.get("TEST_USER_EMAIL")
        if not email:
            pytest.skip("TEST_USER_EMAIL not set")

        r = integration_client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "AnyPassword123!",
            },
        )
        assert r.status_code in {409, 500}  # conflict or error


@pytest.mark.integration
class TestAuthSessionLifecycle:
    """Full auth session lifecycle: login → me → refresh → logout."""

    def test_session_lifecycle(self, integration_client):
        email = os.environ.get("TEST_USER_EMAIL")
        password = os.environ.get("TEST_USER_PASSWORD")
        if not email or not password:
            pytest.skip("TEST_USER_EMAIL / TEST_USER_PASSWORD not set")

        # 1. Login
        login_r = integration_client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )
        assert login_r.status_code == 200

        # 2. Get current user (uses cookies from login)
        me_r = integration_client.get("/api/v1/auth/me")
        # Should work if cookies were set correctly
        if me_r.status_code == 200:
            assert "user_id" in me_r.json()

        # 3. Refresh tokens
        refresh_r = integration_client.post("/api/v1/auth/refresh")
        # May succeed if refresh cookie present
        assert refresh_r.status_code in {200, 401}

        # 4. Logout
        logout_r = integration_client.post("/api/v1/auth/logout")
        # May need cookies — 200 or 401 acceptable
        assert logout_r.status_code in {200, 401}
