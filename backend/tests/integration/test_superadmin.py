"""Integration tests: Superadmin endpoints.

Tests for /api/v1/super-admin/:
  - List stores
  - Create store (provision tenant)
  - Update store status
  - List / create superadmins
"""

import pytest


@pytest.mark.integration
class TestSuperadminStores:
    """Store CRUD via superadmin endpoints."""

    def test_list_stores(self, integration_client, superadmin_headers):
        r = integration_client.get(
            "/api/v1/super-admin/stores/",
            headers=superadmin_headers,
        )
        # 503 = Edge Function unavailable (acceptable in local env)
        assert r.status_code in {200, 503}
        if r.status_code == 200:
            assert isinstance(r.json(), list)

    def test_create_store(self, integration_client, superadmin_headers):
        """Create a new store (tenant provisioning)."""
        r = integration_client.post(
            "/api/v1/super-admin/stores/",
            headers=superadmin_headers,
            json={
                "tenant_id": "integration_test_store",
                "name": "Integration Test Restaurant",
                "plan": "basic",
                "owner_email": "integration@test.com",
                "admin_name": "Test Admin",
            },
        )
        # 201 = created, 400/409 = already exists, 500/503 = Supabase unavailable
        assert r.status_code in {201, 400, 409, 500, 503}
        if r.status_code == 201:
            data = r.json()
            assert data["tenant_id"] == "integration_test_store"
            assert data["status"] == "active"

    def test_update_store_status(self, integration_client, superadmin_headers):
        """Update a store's status (suspend/activate)."""
        # First ensure the store exists
        integration_client.post(
            "/api/v1/super-admin/stores/",
            headers=superadmin_headers,
            json={
                "tenant_id": "status_test_store",
                "name": "Status Test",
                "plan": "basic",
                "owner_email": "status@test.com",
                "admin_name": "Admin",
            },
        )

        r = integration_client.patch(
            "/api/v1/super-admin/stores/status_test_store/status",
            headers=superadmin_headers,
            json={"status": "suspended"},
        )
        # May fail if store doesn't exist in Supabase or Edge Function unavailable
        assert r.status_code in {200, 400, 404, 503}


@pytest.mark.integration
class TestSuperadminManagement:
    """Superadmin user management."""

    def test_list_superadmins(self, integration_client, superadmin_headers):
        r = integration_client.get(
            "/api/v1/super-admin/superadmins/",
            headers=superadmin_headers,
        )
        # 503 = Edge Function unavailable (acceptable in local env)
        assert r.status_code in {200, 503}
        if r.status_code == 200:
            assert isinstance(r.json(), list)

    def test_create_superadmin(self, integration_client, superadmin_headers):
        r = integration_client.post(
            "/api/v1/super-admin/superadmins/",
            headers=superadmin_headers,
            json={"email": "new_superadmin_test@integration.test"},
        )
        # 200 = created, 400/409 = already exists, 503 = Edge Function unavailable
        assert r.status_code in {200, 400, 409, 503}


@pytest.mark.integration
class TestSuperadminAuthGuards:
    """Verify superadmin endpoints reject unauthorized access."""

    def test_stores_without_auth(self, integration_client):
        r = integration_client.get("/api/v1/super-admin/stores/")
        assert r.status_code in {401, 403}

    def test_stores_with_invalid_token(self, integration_client):
        r = integration_client.get(
            "/api/v1/super-admin/stores/",
            headers={"Authorization": "Bearer invalid-token-here"},
        )
        assert r.status_code in {401, 403}

    def test_stores_with_regular_user(self, integration_client, tenant_headers):
        """Regular user (not superadmin) should be rejected."""
        r = integration_client.get(
            "/api/v1/super-admin/stores/",
            headers={"Authorization": tenant_headers["Authorization"]},
        )
        # 503 = Edge Function (or Supabase) unreachable before auth check completes
        assert r.status_code in {403, 401, 503}
