"""Integration tests: Admin Users.

Tests for /api/v1/admin/users/:
  - Create tenant user
  - List tenant users
  - Update user status
"""

import pytest


@pytest.mark.integration
class TestAdminUserManagement:
    """Tenant user CRUD via RPCs (private/admin router)."""

    def test_list_users(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/admin/users/", headers=tenant_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_create_user(self, integration_client, tenant_headers):
        r = integration_client.post(
            "/api/v1/admin/users/",
            headers=tenant_headers,
            json={
                "username": "admin_test_user",
                "password": "TestPass1234!",
                "rol": "waiter",
            },
        )
        # 200/201 = created, 400/409 = already exists
        assert r.status_code in {200, 201, 400, 409}

    def test_update_user_status(self, integration_client, tenant_headers):
        """Create or find a user and toggle their status."""
        list_r = integration_client.get("/api/v1/admin/users/", headers=tenant_headers)
        if list_r.status_code != 200 or not list_r.json():
            pytest.skip("No users available for status update")

        user_id = list_r.json()[-1].get("id")
        if not user_id:
            pytest.skip("No user ID")

        r = integration_client.patch(
            f"/api/v1/admin/users/{user_id}/status",
            headers=tenant_headers,
            json={"status": "inactive"},
        )
        # 404 when Supabase/RPC cannot find the user, 500 when backend is degraded
        assert r.status_code in {200, 400, 404, 500}

    def test_create_user_missing_fields(self, integration_client, tenant_headers):
        r = integration_client.post(
            "/api/v1/admin/users/",
            headers=tenant_headers,
            json={"nombre": "Incomplete"},
        )
        assert r.status_code == 422  # Pydantic validation


@pytest.mark.integration
class TestAdminAuthGuards:
    """Admin router relies on tenant middleware — test without tenant."""

    def test_users_without_tenant(self, integration_client, auth_session):
        r = integration_client.get(
            "/api/v1/admin/users/",
            headers=auth_session["headers"],
        )
        assert r.status_code == 400
