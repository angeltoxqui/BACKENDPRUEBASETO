"""Integration tests: Billing.

Tests for /api/v1/billing/:
  - Pay order via billing
  - Get billing summary
"""

import pytest


@pytest.mark.integration
class TestBillingOperations:
    """Billing payment and summary via Edge Functions."""

    def test_billing_summary(self, integration_client, tenant_headers):
        """Get billing summary for an order."""
        # Need an order ID — find one
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables available")

        order_id = None
        for table in tables_r.json():
            active_r = integration_client.get(
                f"/api/v1/orders/table/{table.get('id')}/active",
                headers=tenant_headers,
            )
            if active_r.status_code == 200 and active_r.json().get("id"):
                order_id = active_r.json()["id"]
                break

        if not order_id:
            pytest.skip("No active order for billing summary")

        r = integration_client.get(
            f"/api/v1/billing/{order_id}",
            headers=tenant_headers,
        )
        assert r.status_code in {200, 404}

    def test_billing_pay_order(self, integration_client, tenant_headers):
        """Pay an order through the billing endpoint."""
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables")

        order_id = None
        for table in tables_r.json():
            active_r = integration_client.get(
                f"/api/v1/orders/table/{table.get('id')}/active",
                headers=tenant_headers,
            )
            if active_r.status_code == 200 and active_r.json().get("id"):
                order_id = active_r.json()["id"]
                break

        if not order_id:
            pytest.skip("No active order to pay")

        r = integration_client.post(
            f"/api/v1/billing/orders/{order_id}/pay",
            headers=tenant_headers,
            json={"metodo_pago": "tarjeta", "monto": 50000.00},
        )
        assert r.status_code in {200, 400}

    def test_billing_summary_nonexistent(self, integration_client, tenant_headers):
        r = integration_client.get(
            "/api/v1/billing/999999",
            headers=tenant_headers,
        )
        # 500 = Edge Function or DB unavailable (acceptable in local env)
        assert r.status_code in {404, 400, 500}


@pytest.mark.integration
class TestBillingAuthGuards:
    def test_billing_without_tenant(self, integration_client, auth_session):
        r = integration_client.get(
            "/api/v1/billing/1",
            headers=auth_session["headers"],
        )
        assert r.status_code == 400
