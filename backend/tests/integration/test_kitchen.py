"""Integration tests: Kitchen.

Tests for /api/v1/kitchen/:
  - Get pending orders
  - Mark order ready
  - Complete order
"""

import pytest


@pytest.mark.integration
class TestKitchenOperations:
    """Kitchen workflow via Edge Functions / RPCs."""

    def test_get_pending_orders(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/kitchen/pending", headers=tenant_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_mark_order_ready(self, integration_client, tenant_headers):
        """Mark a pending kitchen order as ready."""
        pending_r = integration_client.get(
            "/api/v1/kitchen/pending", headers=tenant_headers
        )
        if pending_r.status_code != 200 or not pending_r.json():
            pytest.skip("No pending kitchen orders")

        order_id = pending_r.json()[0].get("id")
        if not order_id:
            pytest.skip("Pending order has no ID")

        r = integration_client.post(
            f"/api/v1/kitchen/{order_id}/mark-ready",
            headers=tenant_headers,
        )
        assert r.status_code in {200, 400}

    def test_complete_order(self, integration_client, tenant_headers):
        """Complete a kitchen order."""
        pending_r = integration_client.get(
            "/api/v1/kitchen/pending", headers=tenant_headers
        )
        if pending_r.status_code != 200 or not pending_r.json():
            pytest.skip("No pending kitchen orders to complete")

        order_id = pending_r.json()[0].get("id")
        if not order_id:
            pytest.skip("No order ID")

        r = integration_client.post(
            f"/api/v1/kitchen/{order_id}/complete",
            headers=tenant_headers,
        )
        assert r.status_code in {200, 400}
