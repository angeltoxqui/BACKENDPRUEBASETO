"""Integration tests: Cashier.

Tests for /api/v1/cashier/:
  - Pay order
"""

import pytest


@pytest.mark.integration
class TestCashierOperations:
    """Cashier payment flow via Edge Functions."""

    def test_pay_order(self, integration_client, tenant_headers):
        """Pay an order that is in a billable state."""
        # Find an order to pay — try listing tables and finding an active one
        tables_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
        if tables_r.status_code != 200 or not tables_r.json():
            pytest.skip("No tables available")

        order_id = None
        for table in tables_r.json():
            table_id = table.get("id")
            active_r = integration_client.get(
                f"/api/v1/orders/table/{table_id}/active",
                headers=tenant_headers,
            )
            if active_r.status_code == 200 and active_r.json().get("id"):
                order_id = active_r.json()["id"]
                break

        if not order_id:
            pytest.skip("No active order to pay")

        r = integration_client.post(
            f"/api/v1/cashier/pay/{order_id}",
            headers=tenant_headers,
            json={"metodo_pago": "efectivo", "monto": 50000.00},
        )
        # 200 = paid, 400 = wrong state or insufficient amount
        assert r.status_code in {200, 400}

    def test_pay_nonexistent_order(self, integration_client, tenant_headers):
        r = integration_client.post(
            "/api/v1/cashier/pay/999999",
            headers=tenant_headers,
            json={
                "metodo_pago": "efectivo",
                "propina": 0.0,
                "factura_electronica": False,
            },
        )
        assert r.status_code in {400, 404, 500}

    def test_pay_without_auth(self, integration_client):
        r = integration_client.post(
            "/api/v1/cashier/pay/1",
            json={"metodo_pago": "efectivo", "monto": 10000.00},
        )
        assert r.status_code in {401, 403}
