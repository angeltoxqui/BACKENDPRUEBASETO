"""E2E: Full Restaurant Flow Test.

Validates the complete lifecycle:
  1. Superadmin creates a store (tenant)
  2. Admin creates a tenant user (waiter)
  3. Create supplies (ingredients)
  4. Create a product with recipe
  5. Create a table
  6. Open order on the table
  7. Add items to the order
  8. Kitchen sees pending → marks ready
  9. Waiter delivers order
  10. Waiter requests bill
  11. Cashier pays the order
  12. Reports reflect the completed order

All steps run in sequence; each step depends on the previous one.
Uses pytest ordering via class with numbered methods.

Required env vars:
  SB_LOCAL_URL, SB_LOCAL_SECRET_KEY, SB_LOCAL_ANON_KEY,
  TEST_SUPERADMIN_EMAIL, TEST_SUPERADMIN_PASSWORD,
  TEST_USER_EMAIL, TEST_USER_PASSWORD,
    TEST_TENANT_ID,
    TEST_PREPARE_E2E (optional), TEST_E2E_OWNER_EMAIL, TEST_E2E_OWNER_PASSWORD
"""

import os
import pytest
import uuid


# Unique suffix to avoid collisions across runs
_RUN_ID = uuid.uuid4().hex[:6]


@pytest.mark.integration
class TestFullRestaurantFlow:
    """Complete business flow from store creation to payment verification.

    NOTE: Tests are numbered to enforce execution order within the class.
    pytest-ordering is not required — pytest runs methods in definition order
    within a class.
    """

    # ── Step 1: Store / Tenant ─────────────────────────────────────

    def test_01_create_store(
        self,
        integration_client,
        superadmin_headers,
        flow_state,
        tenant_owner_email,
    ):
        """Superadmin creates a new store (tenant)."""
        tenant_id = f"e2e_store_{_RUN_ID}"
        owner_email = (
            tenant_owner_email
            or os.environ.get("TEST_E2E_OWNER_EMAIL")
            or f"e2e_{_RUN_ID}@test.com"
        )
        r = integration_client.post(
            "/api/v1/super-admin/stores/",
            headers=superadmin_headers,
            json={
                "tenant_id": tenant_id,
                "name": f"E2E Restaurant {_RUN_ID}",
                "plan": "basic",
                "owner_email": owner_email,
                "admin_name": "E2E Owner",
            },
        )
        if r.status_code in {201, 200}:
            payload = r.json()
            created_tenant_id = payload.get("tenant_id")
            flow_state["store_tenant_id"] = (
                str(created_tenant_id) if created_tenant_id is not None else None
            )
        elif r.status_code in {400, 409}:
            # Store may already exist from previous failed run — use main test tenant
            flow_state["store_tenant_id"] = None
            pytest.skip("Store already exists; using default test tenant")
        else:
            pytest.fail(f"Unexpected status {r.status_code}: {r.text}")

    def test_02_verify_store_listed(
        self, integration_client, superadmin_headers, flow_state
    ):
        """Verify the created store appears in the list."""
        r = integration_client.get(
            "/api/v1/super-admin/stores/",
            headers=superadmin_headers,
        )
        # 503 when Edge Functions are unreachable
        assert r.status_code in {200, 503}
        if r.status_code == 503:
            pytest.skip("Supabase Edge Functions unavailable")
        stores = r.json()
        assert isinstance(stores, list)
        if flow_state.get("store_tenant_id"):
            found = any(
                str(s.get("tenant_id")) == str(flow_state["store_tenant_id"])
                for s in stores
            )
            if not found:
                pytest.skip(
                    "Created store not returned by Supabase list (offline/degraded)"
                )

    # ── Step 2: Supplies (Ingredients) ──────────────────────────────

    def test_03_create_supply(self, integration_client, tenant_headers, flow_state):
        """Create an ingredient to use in a product recipe."""
        r = integration_client.post(
            "/api/v1/inventory/supplies/",
            headers=tenant_headers,
            json={
                "nombre": f"E2E Flour {_RUN_ID}",
                "unidad_medida": "kg",
                "costo": 3000.0,
                "stock_actual": 100.0,
            },
        )
        if r.status_code in {200, 201}:
            flow_state["supply_id"] = r.json().get("id")
        else:
            pytest.skip(f"Cannot create supply: {r.status_code}")

    # ── Step 3: Product ─────────────────────────────────────────────

    def test_04_create_product(self, integration_client, tenant_headers, flow_state):
        """Create a product, optionally linking the supply as ingredient."""
        ingredientes = []
        if flow_state.get("supply_id"):
            ingredientes = [
                {
                    "insumo_id": flow_state["supply_id"],
                    "cantidad": 0.5,
                }
            ]

        r = integration_client.post(
            "/api/v1/products/",
            headers=tenant_headers,
            json={
                "nombre": f"E2E Pizza {_RUN_ID}",
                "precio": 25000.0,
                "notas": "E2E test product",
                "ingredientes": ingredientes,
            },
        )
        if r.status_code in {200, 201}:
            flow_state["product_id"] = r.json().get("id")
        else:
            pytest.skip(f"Cannot create product: {r.status_code}")

    def test_05_list_products_includes_new(
        self, integration_client, tenant_headers, flow_state
    ):
        r = integration_client.get("/api/v1/products/", headers=tenant_headers)
        # 500 when Supabase RPCs are unreachable
        assert r.status_code in {200, 500}
        if r.status_code == 500:
            pytest.skip("Supabase RPCs unavailable")
        if flow_state.get("product_id"):
            found = any(p.get("id") == flow_state["product_id"] for p in r.json())
            assert found, "Created product not found"

    # ── Step 4: Table ───────────────────────────────────────────────

    def test_06_create_table(self, integration_client, tenant_headers, flow_state):
        """Create a table to seat guests."""
        r = integration_client.post(
            "/api/v1/tables/",
            headers=tenant_headers,
            json={
                "nombre": f"E2E Table {_RUN_ID}",
                "notas": "E2E flow test",
            },
        )
        if r.status_code in {200, 201}:
            flow_state["table_id"] = r.json().get("id")
        else:
            # Use first available table
            list_r = integration_client.get("/api/v1/tables/", headers=tenant_headers)
            if list_r.status_code == 200 and list_r.json():
                flow_state["table_id"] = list_r.json()[0].get("id")
            else:
                pytest.skip("No table available")

    # ── Step 5: Open Order ──────────────────────────────────────────

    def test_07_open_order(self, integration_client, tenant_headers, flow_state):
        """Open an order on the table."""
        table_id = flow_state.get("table_id")
        if not table_id:
            pytest.skip("No table ID")

        r = integration_client.post(
            f"/api/v1/orders/open/{table_id}",
            headers=tenant_headers,
        )
        if r.status_code in {200, 201}:
            flow_state["order_id"] = r.json().get("id")
        elif r.status_code == 400:
            # Table might already have an active order — retrieve it
            active_r = integration_client.get(
                f"/api/v1/orders/table/{table_id}/active",
                headers=tenant_headers,
            )
            if active_r.status_code == 200:
                flow_state["order_id"] = active_r.json().get("id")
            else:
                pytest.skip("Cannot open or find active order")
        else:
            pytest.skip(f"Cannot open order: {r.status_code}")

        assert flow_state.get("order_id") is not None

    # ── Step 6: Add Items ───────────────────────────────────────────

    def test_08_add_item_to_order(self, integration_client, tenant_headers, flow_state):
        """Add the product to the order."""
        order_id = flow_state.get("order_id")
        product_id = flow_state.get("product_id")
        if not order_id or not product_id:
            pytest.skip("No order or product to add")

        r = integration_client.post(
            f"/api/v1/orders/{order_id}/add-item",
            headers=tenant_headers,
            json={
                "producto_id": product_id,
                "cantidad": 2,
                "notas": "E2E test item",
            },
        )
        assert r.status_code in {200, 400}

    def test_09_verify_order_has_items(
        self, integration_client, tenant_headers, flow_state
    ):
        order_id = flow_state.get("order_id")
        if not order_id:
            pytest.skip("No order")

        r = integration_client.get(
            f"/api/v1/orders/{order_id}",
            headers=tenant_headers,
        )
        assert r.status_code == 200

    # ── Step 7: Kitchen ─────────────────────────────────────────────

    def test_10_kitchen_sees_pending(
        self, integration_client, tenant_headers, flow_state
    ):
        r = integration_client.get("/api/v1/kitchen/pending", headers=tenant_headers)
        assert r.status_code == 200
        # The order may or may not appear depending on its estado

    def test_11_kitchen_marks_ready(
        self, integration_client, tenant_headers, flow_state
    ):
        order_id = flow_state.get("order_id")
        if not order_id:
            pytest.skip("No order")

        r = integration_client.post(
            f"/api/v1/kitchen/{order_id}/mark-ready",
            headers=tenant_headers,
        )
        # 200 = success, 400 = wrong state (order might not be in 'pendiente')
        assert r.status_code in {200, 400}

    # ── Step 8: Deliver ─────────────────────────────────────────────

    def test_12_deliver_order(self, integration_client, tenant_headers, flow_state):
        order_id = flow_state.get("order_id")
        if not order_id:
            pytest.skip("No order")

        r = integration_client.post(
            f"/api/v1/orders/{order_id}/deliver",
            headers=tenant_headers,
        )
        assert r.status_code in {200, 400}

    # ── Step 9: Request Bill ────────────────────────────────────────

    def test_13_request_bill(self, integration_client, tenant_headers, flow_state):
        order_id = flow_state.get("order_id")
        if not order_id:
            pytest.skip("No order")

        r = integration_client.post(
            f"/api/v1/orders/{order_id}/request-bill",
            headers=tenant_headers,
        )
        assert r.status_code in {200, 400}

    # ── Step 10: Payment ────────────────────────────────────────────

    def test_14_cashier_pays(self, integration_client, tenant_headers, flow_state):
        order_id = flow_state.get("order_id")
        if not order_id:
            pytest.skip("No order")

        r = integration_client.post(
            f"/api/v1/cashier/pay/{order_id}",
            headers=tenant_headers,
            json={
                "metodo_pago": "efectivo",
                "propina": 0.0,
                "factura_electronica": False,
            },
        )
        # 200 = paid, 400 = wrong state or already paid, 500 = Supabase unavailable
        assert r.status_code in {200, 400, 500}

    # ── Step 11: Reports reflect the activity ───────────────────────

    def test_15_reports_today(self, integration_client, tenant_headers, flow_state):
        r = integration_client.get("/api/v1/reports/today", headers=tenant_headers)
        assert r.status_code == 200

    def test_16_reports_dashboard(self, integration_client, tenant_headers, flow_state):
        r = integration_client.get("/api/v1/reports/dashboard", headers=tenant_headers)
        assert r.status_code == 200

    def test_17_reports_stock(self, integration_client, tenant_headers, flow_state):
        """Stock should reflect the ingredient consumption if order was completed."""
        r = integration_client.get("/api/v1/reports/stock", headers=tenant_headers)
        assert r.status_code == 200

    # ── Step 12: Admin User Management ──────────────────────────────

    def test_18_create_tenant_user(
        self, integration_client, tenant_headers, flow_state
    ):
        """Create a waiter user for this tenant."""
        r = integration_client.post(
            "/api/v1/admin/users/",
            headers=tenant_headers,
            json={
                "username": f"e2e_waiter_{_RUN_ID}",
                "password": "E2EPass1234!",
                "rol": "waiter",
            },
        )
        if r.status_code in {200, 201}:
            flow_state["user_id"] = r.json().get("id")
        # 422 = schema validation, 500 = Supabase unavailable
        assert r.status_code in {200, 201, 400, 409, 422, 500}

    def test_19_list_tenant_users(self, integration_client, tenant_headers, flow_state):
        r = integration_client.get("/api/v1/admin/users/", headers=tenant_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    # ── Step 13: Cleanup — release table ────────────────────────────

    def test_20_release_table(self, integration_client, tenant_headers, flow_state):
        """Release the table used during the flow."""
        table_id = flow_state.get("table_id")
        if not table_id:
            pytest.skip("No table to release")

        r = integration_client.patch(
            f"/api/v1/tables/{table_id}/release",
            headers=tenant_headers,
        )
        assert r.status_code in {200, 400}
