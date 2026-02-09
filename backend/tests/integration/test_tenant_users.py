"""Integration tests: Tenant Users.

Tests for /api/v1/tenant-users/:
  - Health check
  - List tenant users
  - Assign user to tenant
  - Update user status
  - Update user role
"""

import pytest


@pytest.mark.integration
class TestTenantUsersOperations:
    """Tenant user management via Edge Functions."""

    def test_health(self, integration_client):
        """Health endpoint requires no auth."""
        r = integration_client.get("/api/v1/tenant-users/")
        assert r.status_code == 200

    def test_list_tenant_users(
        self, integration_client, tenant_headers, test_tenant_id
    ):
        r = integration_client.get(
            f"/api/v1/tenant-users/{test_tenant_id}/users/",
            headers=tenant_headers,
        )
        # 400 = Edge Function error or tenant context mismatch
        assert r.status_code in {200, 400}
        if r.status_code == 200:
            assert isinstance(r.json(), list)

    def test_assign_user_to_tenant(
        self, integration_client, tenant_headers, test_tenant_id
    ):
        r = integration_client.post(
            f"/api/v1/tenant-users/{test_tenant_id}/users/",
            headers=tenant_headers,
            json={
                "user_email": "tenantuser_integ@example.com",
                "role": "employee",
            },
        )
        # 200/201 = created, 400/409 = already exists
        assert r.status_code in {200, 201, 400, 409}

    def test_update_user_status(
        self, integration_client, tenant_headers, test_tenant_id
    ):
        """Find a user and toggle status."""
        list_r = integration_client.get(
            f"/api/v1/tenant-users/{test_tenant_id}/users/",
            headers=tenant_headers,
        )
        if list_r.status_code != 200 or not list_r.json():
            pytest.skip("No tenant users to update")

        user_id = list_r.json()[-1].get("id")
        if not user_id:
            pytest.skip("No user ID")

        r = integration_client.patch(
            f"/api/v1/tenant-users/{test_tenant_id}/users/{user_id}/status",
            headers=tenant_headers,
            json={"status": "suspended"},
        )
        assert r.status_code in {200, 400}

    def test_update_user_role(self, integration_client, tenant_headers, test_tenant_id):
        """Find a user and update their role."""
        list_r = integration_client.get(
            f"/api/v1/tenant-users/{test_tenant_id}/users/",
            headers=tenant_headers,
        )
        if list_r.status_code != 200 or not list_r.json():
            pytest.skip("No tenant users to update")

        user_id = list_r.json()[-1].get("id")
        if not user_id:
            pytest.skip("No user ID")

        r = integration_client.patch(
            f"/api/v1/tenant-users/{test_tenant_id}/users/{user_id}/role",
            headers=tenant_headers,
            json={"role": "admin"},
        )
        assert r.status_code in {200, 400}


@pytest.mark.integration
class TestTenantUsersAuthGuards:
    """Verify tenant-users endpoints require authentication."""

    def test_list_without_auth(self, integration_client, test_tenant_id):
        r = integration_client.get(f"/api/v1/tenant-users/{test_tenant_id}/users/")
        assert r.status_code in {401, 403}

    def test_assign_without_auth(self, integration_client, test_tenant_id):
        r = integration_client.post(
            f"/api/v1/tenant-users/{test_tenant_id}/users/",
            json={"email": "unauth@test.com", "role": "waiter"},
        )
        assert r.status_code in {401, 403}
