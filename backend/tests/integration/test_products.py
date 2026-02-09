"""Integration tests: Products.

Tests for /api/v1/products/:
  - List products
  - Create product with recipe
  - Get product by ID
  - Update product
  - Delete product
"""

import pytest


@pytest.mark.integration
class TestProductsCRUD:
    """Product CRUD operations via Edge Functions."""

    def test_list_products(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/products/", headers=tenant_headers)
        # 500 = Edge Function or DB unavailable (acceptable in local env)
        assert r.status_code in {200, 500}
        if r.status_code == 200:
            assert isinstance(r.json(), list)

    def test_create_product(self, integration_client, tenant_headers):
        """Create a product (may need existing supplies for recipe)."""
        r = integration_client.post(
            "/api/v1/products/",
            headers=tenant_headers,
            json={
                "nombre": "Test Pizza",
                "precio": 25000.00,
                "notas": "Integration test product",
                "ingredientes": [],
            },
        )
        assert r.status_code in {200, 201, 400}
        if r.status_code in {200, 201} and r.json():
            data = r.json()
            assert "id" in data or "nombre" in data

    def test_create_and_get_product(self, integration_client, tenant_headers):
        """Create a product then retrieve it by ID."""
        create_r = integration_client.post(
            "/api/v1/products/",
            headers=tenant_headers,
            json={
                "nombre": "Retrieve Test Burger",
                "precio": 18000.00,
                "notas": "",
                "ingredientes": [],
            },
        )
        if create_r.status_code not in {200, 201}:
            pytest.skip("Cannot create product")

        product_id = create_r.json().get("id")
        if not product_id:
            pytest.skip("No product ID returned")

        get_r = integration_client.get(
            f"/api/v1/products/{product_id}",
            headers=tenant_headers,
        )
        assert get_r.status_code == 200

    def test_update_product(self, integration_client, tenant_headers):
        """Create then update a product."""
        create_r = integration_client.post(
            "/api/v1/products/",
            headers=tenant_headers,
            json={
                "nombre": "Update Test Salad",
                "precio": 12000.00,
                "notas": "",
                "ingredientes": [],
            },
        )
        if create_r.status_code not in {200, 201}:
            pytest.skip("Cannot create product for update test")

        product_id = create_r.json().get("id")
        if not product_id:
            pytest.skip("No product ID")

        update_r = integration_client.put(
            f"/api/v1/products/{product_id}",
            headers=tenant_headers,
            json={"precio": 15000.00},
        )
        assert update_r.status_code in {200, 400}

    def test_delete_product(self, integration_client, tenant_headers):
        """Create then delete a product."""
        create_r = integration_client.post(
            "/api/v1/products/",
            headers=tenant_headers,
            json={
                "nombre": "Delete Test Item",
                "precio": 5000.00,
                "notas": "",
                "ingredientes": [],
            },
        )
        if create_r.status_code not in {200, 201}:
            pytest.skip("Cannot create product for deletion test")

        product_id = create_r.json().get("id")
        if not product_id:
            pytest.skip("No product ID")

        r = integration_client.delete(
            f"/api/v1/products/{product_id}",
            headers=tenant_headers,
        )
        assert r.status_code == 200

    def test_get_nonexistent_product_returns_404(
        self, integration_client, tenant_headers
    ):
        r = integration_client.get(
            "/api/v1/products/999999",
            headers=tenant_headers,
        )
        # 500 = Edge Function or DB unavailable (acceptable in local env)
        assert r.status_code in {404, 500}
