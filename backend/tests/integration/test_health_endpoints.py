"""Integration tests: Health endpoints.

Validates that every module's health endpoint returns 200.
These tests do NOT require Supabase or authentication — they only verify
that the FastAPI app starts cleanly and all routes are registered.
"""

import pytest


class TestGlobalHealth:
    """Global /health endpoint."""

    def test_global_health(self, test_client):
        r = test_client.get("/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"


class TestModuleHealthEndpoints:
    """Health endpoints for each module.

    Most module health endpoints are behind auth middleware, so we test
    them with integration_client + tenant_headers when available.
    """

    # --- Public health endpoints (no auth) ---

    @pytest.mark.integration
    def test_superadmin_health(self, integration_client, superadmin_headers):
        r = integration_client.get("/api/v1/super-admin/", headers=superadmin_headers)
        assert r.status_code == 200
        assert r.json()["module"] == "super-admin"

    @pytest.mark.integration
    def test_tenant_users_health(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/tenant-users/", headers=tenant_headers)
        assert r.status_code == 200
        assert r.json()["module"] == "tenant-users"

    # --- Protected health endpoints (auth + tenant) ---

    @pytest.mark.integration
    def test_inventory_health(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/inventory/", headers=tenant_headers)
        assert r.status_code == 200

    @pytest.mark.integration
    def test_orders_health(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/orders/", headers=tenant_headers)
        assert r.status_code == 200
        assert r.json()["module"] == "orders"

    @pytest.mark.integration
    def test_kitchen_health(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/kitchen/", headers=tenant_headers)
        assert r.status_code == 200
        assert r.json()["module"] == "kitchen"

    @pytest.mark.integration
    def test_cashier_health(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/cashier/", headers=tenant_headers)
        assert r.status_code == 200
        assert r.json()["module"] == "cashier"

    # --- Private health endpoints (tenant header only) ---

    @pytest.mark.integration
    def test_admin_health(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/admin/", headers=tenant_headers)
        assert r.status_code == 200
        assert r.json()["module"] == "admin"

    @pytest.mark.integration
    def test_billing_health(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/billing/", headers=tenant_headers)
        assert r.status_code == 200
        assert r.json()["module"] == "billing"

    @pytest.mark.integration
    def test_reports_health(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/reports/", headers=tenant_headers)
        assert r.status_code == 200
        assert r.json()["module"] == "reports"


class TestAuthRequiredEndpoints:
    """Verify endpoints reject unauthenticated requests."""

    def test_protected_without_auth_returns_401_or_403(self, test_client):
        """Protected endpoints without Bearer token should fail."""
        endpoints = [
            "/api/v1/inventory/",
            "/api/v1/orders/",
            "/api/v1/products/",
            "/api/v1/tables/",
            "/api/v1/kitchen/",
            "/api/v1/cashier/",
        ]
        for ep in endpoints:
            r = test_client.get(ep)
            assert r.status_code in {401, 403}, f"{ep} returned {r.status_code}"

    def test_superadmin_without_auth_returns_401_or_403(self, test_client):
        """Superadmin endpoints without token should fail."""
        r = test_client.get("/api/v1/super-admin/stores/")
        assert r.status_code in {401, 403}
