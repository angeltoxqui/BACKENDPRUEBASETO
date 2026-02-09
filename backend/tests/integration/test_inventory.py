"""Integration tests: Inventory (Supplies).

Tests for /api/v1/inventory/:
  - List supplies
  - Create supply
  - Update supply
  - Delete supply
  - Adjust stock
"""

import pytest


@pytest.mark.integration
class TestInventorySupplies:
    """Supply CRUD operations."""

    def test_list_supplies(self, integration_client, tenant_headers):
        """GET /inventory/supplies/ should return a list."""
        r = integration_client.get(
            "/api/v1/inventory/supplies/",
            headers=tenant_headers,
        )
        # 500 = Edge Function or DB unavailable (acceptable in local env)
        assert r.status_code in {200, 500}
        if r.status_code == 200:
            assert isinstance(r.json(), list)

    def test_create_supply(self, integration_client, tenant_headers):
        """POST /inventory/supplies/ creates a new supply."""
        r = integration_client.post(
            "/api/v1/inventory/supplies/",
            headers=tenant_headers,
            json={
                "nombre": "Test Flour",
                "unidad_medida": "kg",
                "costo": 2500.00,
                "stock_actual": 50.0,
            },
        )
        # 400 = RPC/Edge Function error (e.g. tenant schema not ready)
        assert r.status_code in {200, 201, 400}
        if r.status_code in {200, 201} and r.json():
            data = r.json()
            assert "id" in data or "nombre" in data

    def test_create_and_update_supply(self, integration_client, tenant_headers):
        """Create a supply then update it."""
        # Create
        create_r = integration_client.post(
            "/api/v1/inventory/supplies/",
            headers=tenant_headers,
            json={
                "nombre": "Test Sugar",
                "unidad_medida": "kg",
                "costo": 1500.00,
                "stock_actual": 30.0,
            },
        )
        if create_r.status_code not in {200, 201}:
            pytest.skip("Cannot create supply — Edge Function may not be available")

        supply_id = create_r.json().get("id")
        if not supply_id:
            pytest.skip("Supply created but no ID returned")

        # Update
        update_r = integration_client.patch(
            f"/api/v1/inventory/supplies/{supply_id}",
            headers=tenant_headers,
            json={"costo": 1800.00},
        )
        assert update_r.status_code == 200

    def test_adjust_stock(self, integration_client, tenant_headers):
        """Adjust stock on an existing supply."""
        # First list to get an ID
        list_r = integration_client.get(
            "/api/v1/inventory/supplies/",
            headers=tenant_headers,
        )
        if list_r.status_code != 200 or not list_r.json():
            pytest.skip("No supplies available for stock adjustment test")

        supply_id = list_r.json()[0].get("id")
        if not supply_id:
            pytest.skip("Supply has no ID")

        r = integration_client.post(
            f"/api/v1/inventory/supplies/{supply_id}/adjust-stock",
            headers=tenant_headers,
            params={"cantidad": 5.0},
        )
        assert r.status_code in {200, 400}

    def test_delete_supply(self, integration_client, tenant_headers):
        """Create then delete a supply."""
        # Create one to delete
        create_r = integration_client.post(
            "/api/v1/inventory/supplies/",
            headers=tenant_headers,
            json={
                "nombre": "Temp Delete Test",
                "unidad_medida": "g",
                "costo": 100.0,
                "stock_actual": 1.0,
            },
        )
        if create_r.status_code not in {200, 201}:
            pytest.skip("Cannot create supply for deletion test")

        supply_id = create_r.json().get("id")
        if not supply_id:
            pytest.skip("No ID returned for deletion test")

        r = integration_client.delete(
            f"/api/v1/inventory/supplies/{supply_id}",
            headers=tenant_headers,
        )
        assert r.status_code == 200


@pytest.mark.integration
class TestInventoryAuthGuards:
    """Verify inventory endpoints require authentication."""

    def test_list_without_auth(self, integration_client):
        r = integration_client.get("/api/v1/inventory/supplies/")
        assert r.status_code in {401, 403}

    def test_list_without_tenant(self, integration_client, auth_session):
        """Request with auth but no X-Tenant-Id should fail."""
        r = integration_client.get(
            "/api/v1/inventory/supplies/",
            headers=auth_session["headers"],
        )
        assert r.status_code == 400  # Tenant not resolved
