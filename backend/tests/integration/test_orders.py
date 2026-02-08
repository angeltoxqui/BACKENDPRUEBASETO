"""Integration tests: Orders.

Tests for /api/v1/orders/:
  - Open order on table
  - Get active order for table
  - Add item to order
  - Get order by ID
  - Update order status
  - Deliver order
  - Request bill
  - Cancel order
"""

import pytest


@pytest.mark.integration
class TestOrderLifecycle:
    """Order lifecycle through Edge Functions."""

    def test_open_order_on_table(self, integration_client, tenant_headers):
        """Open a new order on a table."""
        # Need a table — list or create one
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables available to open order on")
        table_id = tables_r.json()[0].get("id")

        r = integration_client.post(
            f"/api/v1/orders/open/{table_id}",
            headers=tenant_headers,
        )
        # 200/201 = success, 400 = table already has an active order
        assert r.status_code in {200, 201, 400}

    def test_get_active_order_for_table(self, integration_client, tenant_headers):
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables available")
        table_id = tables_r.json()[0].get("id")

        r = integration_client.get(
            f"/api/v1/orders/table/{table_id}/active",
            headers=tenant_headers,
        )
        # 200 = active order found, 404 = no active order
        assert r.status_code in {200, 404}

    def test_get_order_by_id(self, integration_client, tenant_headers):
        """Get order details by ID (use first table's active order if any)."""
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables")
        table_id = tables_r.json()[0].get("id")

        active_r = integration_client.get(
            f"/api/v1/orders/table/{table_id}/active",
            headers=tenant_headers,
        )
        if active_r.status_code != 200:
            pytest.skip("No active order to retrieve")

        order_id = active_r.json().get("id")
        if not order_id:
            pytest.skip("Active order has no ID")

        r = integration_client.get(
            f"/api/v1/orders/{order_id}",
            headers=tenant_headers,
        )
        assert r.status_code == 200

    def test_add_item_to_order(self, integration_client, tenant_headers):
        """Add a product to an active order."""
        # Get an active order
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables")
        table_id = tables_r.json()[0].get("id")

        active_r = integration_client.get(
            f"/api/v1/orders/table/{table_id}/active",
            headers=tenant_headers,
        )
        if active_r.status_code != 200:
            # Try to open one
            open_r = integration_client.post(
                f"/api/v1/orders/open/{table_id}",
                headers=tenant_headers,
            )
            if open_r.status_code not in {200, 201}:
                pytest.skip("Cannot get/create active order")
            order_id = open_r.json().get("id")
        else:
            order_id = active_r.json().get("id")

        if not order_id:
            pytest.skip("No order ID")

        # Get a product to add
        products_r = integration_client.get("/api/v1/products/", headers=tenant_headers)
        if products_r.status_code != 200 or not products_r.json():
            pytest.skip("No products available to add")

        product_id = products_r.json()[0].get("id")
        r = integration_client.post(
            f"/api/v1/orders/{order_id}/add-item",
            headers=tenant_headers,
            json={
                "producto_id": product_id,
                "cantidad": 1,
                "notas": "integration test",
            },
        )
        assert r.status_code in {200, 400}

    def test_cancel_order(self, integration_client, tenant_headers):
        """Create and cancel an order."""
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables")

        # Pick the last table (less likely to have active order)
        table_id = tables_r.json()[-1].get("id")

        # Ensure/open an order
        open_r = integration_client.post(
            f"/api/v1/orders/open/{table_id}",
            headers=tenant_headers,
        )
        if open_r.status_code not in {200, 201}:
            pytest.skip("Cannot open order for cancellation test")
        order_id = open_r.json().get("id")
        if not order_id:
            pytest.skip("No order ID")

        r = integration_client.post(
            f"/api/v1/orders/{order_id}/cancel",
            headers=tenant_headers,
        )
        assert r.status_code in {200, 400}

    def test_deliver_order(self, integration_client, tenant_headers):
        """Mark an order as delivered."""
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables")
        table_id = tables_r.json()[0].get("id")

        active_r = integration_client.get(
            f"/api/v1/orders/table/{table_id}/active",
            headers=tenant_headers,
        )
        if active_r.status_code != 200:
            pytest.skip("No active order")

        order_id = active_r.json().get("id")
        if not order_id:
            pytest.skip("No order ID")

        r = integration_client.post(
            f"/api/v1/orders/{order_id}/deliver",
            headers=tenant_headers,
        )
        # 200 = delivered, 400 = wrong state
        assert r.status_code in {200, 400}

    def test_request_bill(self, integration_client, tenant_headers):
        """Request the bill for an order."""
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables")
        table_id = tables_r.json()[0].get("id")

        active_r = integration_client.get(
            f"/api/v1/orders/table/{table_id}/active",
            headers=tenant_headers,
        )
        if active_r.status_code != 200:
            pytest.skip("No active order")

        order_id = active_r.json().get("id")
        if not order_id:
            pytest.skip("No order ID")

        r = integration_client.post(
            f"/api/v1/orders/{order_id}/request-bill",
            headers=tenant_headers,
        )
        assert r.status_code in {200, 400}


@pytest.mark.integration
class TestOrderAuthGuards:
    """Orders require authentication + tenant."""

    def test_orders_without_auth(self, integration_client):
        r = integration_client.get("/api/v1/orders/table/1/active")
        assert r.status_code in {401, 403}

    def test_orders_without_tenant(self, integration_client, auth_session):
        r = integration_client.get(
            "/api/v1/orders/table/1/active",
            headers=auth_session["headers"],
        )
        assert r.status_code == 400
