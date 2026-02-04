"""
Tests de integración para verificar paridad FastAPI ↔ Edge Functions.

Estos tests validan que los routers públicos que ahora usan Edge Functions
produzcan las mismas respuestas que las llamadas directas a Edge Functions.
"""

import pytest
import httpx
from backend.tests.utils.test_helpers import TestHelpers
from backend.app.core.config import get_settings


class TestPublicRoutersEdgeIntegration:
    """Tests de integración para routers públicos usando Edge Functions."""

    @pytest.fixture
    def superadmin_headers(self):
        """Headers de autenticación para superadmin (sin tenant_id)."""
        return TestHelpers.get_auth_headers(role="superadmin")

    @pytest.fixture
    def admin_headers(self):
        """Headers de autenticación para admin de tenant."""
        return TestHelpers.get_auth_headers("tenant_000001", "admin")

    async def test_list_stores_match(self, fastapi_test_client, superadmin_headers):
        """Test que FastAPI /api/super-admin/stores = Edge Function tenant_management."""

        edge_payload = TestHelpers.get_edge_payload(
            action="list",
            data={"user_id": "test-superadmin-uuid"},
            # No tenant - superadmin opera globalmente
        )

        await TestHelpers.assert_fastapi_edge_match(
            fastapi_client=fastapi_test_client,
            fastapi_endpoint="/api/super-admin/stores/",
            edge_function="tenant_management",
            edge_payload=edge_payload,
            headers=superadmin_headers,
        )

    async def test_create_store_rpc_integration(
        self, fastapi_test_client, superadmin_headers
    ):
        """Test que el endpoint de creación de tienda funcione con RPC."""

        store_data = {
            "tenant_id": "tenant_000999",
            "name": "Test Store",
            "plan": "basic",
            "owner_email": "test@example.com",
            "admin_name": "Test Admin",
        }

        # Test directo al endpoint FastAPI
        response = await fastapi_test_client.post(
            "/api/super-admin/stores/", json=store_data, headers=superadmin_headers
        )

        # Verificar estructura de respuesta
        assert response.status_code in [200, 201]
        response_data = response.json()
        assert "tenant_id" in response_data
        assert "schema_name" in response_data
        assert response_data["tenant_id"] == store_data["tenant_id"]
        print(f"✅ Store creation via RPC successful: {response_data['tenant_id']}")

    async def test_list_superadmins_match(
        self, fastapi_test_client, superadmin_headers
    ):
        """Test que FastAPI /api/super-admin/superadmins = Edge Function superadmin_management."""

        edge_payload = TestHelpers.get_edge_payload(
            action="list",
            data={"user_id": "test-superadmin-uuid"},
            # No tenant - operación global
        )

        await TestHelpers.assert_fastapi_edge_match(
            fastapi_client=fastapi_test_client,
            fastapi_endpoint="/api/super-admin/superadmins/",
            edge_function="superadmin_management",
            edge_payload=edge_payload,
            headers=superadmin_headers,
        )

    async def test_list_tenant_users_match(self, fastapi_test_client, admin_headers):
        """Test que FastAPI /api/tenant-users/{id}/users = Edge Function tenant_user_management."""

        tenant_id = "tenant_000001"
        edge_payload = TestHelpers.get_edge_payload(
            action="list_users",
            tenant=tenant_id,
            data={"requesting_user_id": "test-admin-uuid"},
        )

        await TestHelpers.assert_fastapi_edge_match(
            fastapi_client=fastapi_test_client,
            fastapi_endpoint=f"/api/tenant-users/{tenant_id}/users/",
            edge_function="tenant_user_management",
            edge_payload=edge_payload,
            headers=admin_headers,
        )

    async def test_assign_user_to_tenant_match(
        self, fastapi_test_client, admin_headers
    ):
        """Test que FastAPI assign user = Edge Function tenant_user_management."""

        tenant_id = "tenant_000001"
        user_data = {"user_email": "newuser@example.com", "role": "employee"}

        edge_payload = TestHelpers.get_edge_payload(
            action="assign_user",
            tenant=tenant_id,
            data={
                "user_email": user_data["user_email"],
                "role": user_data["role"],
                "assigned_by": "test-admin-uuid",
            },
        )

        # Test POST request
        fastapi_response = await fastapi_test_client.post(
            f"/api/tenant-users/{tenant_id}/users/",
            json=user_data,
            headers=admin_headers,
        )

        # Compare with direct Edge Function call
        settings = get_settings()
        import os

        base_url = os.environ.get("SB_LOCAL_URL") or settings.SUPABASE_URL
        service_key = (
            os.environ.get("SB_LOCAL_SECRET_KEY") or settings.SUPABASE_SERVICE_ROLE_KEY
        )

        async with httpx.AsyncClient() as client:
            edge_response = await client.post(
                f"{base_url}/functions/v1/tenant_user_management",
                json=edge_payload,
                headers={
                    "Authorization": f"Bearer {service_key}",
                    "Content-Type": "application/json",
                },
            )

        assert fastapi_response.status_code == edge_response.status_code
        print("✅ User assignment FastAPI ↔ Edge Function match verified")

    @pytest.mark.integration
    async def test_edge_functions_availability(self):
        """Test que las Edge Functions estén disponibles y respondiendo."""

        settings = get_settings()
        import os

        base_url = os.environ.get("SB_LOCAL_URL") or settings.SUPABASE_URL
        service_key = (
            os.environ.get("SB_LOCAL_SECRET_KEY") or settings.SUPABASE_SERVICE_ROLE_KEY
        )

        edge_functions = [
            "tenant_management",
            "superadmin_management",
            "tenant_user_management",
        ]

        async with httpx.AsyncClient() as client:
            for func_name in edge_functions:
                try:
                    response = await client.post(
                        f"{base_url}/functions/v1/{func_name}",
                        json={"action": "health_check"},
                        headers={
                            "Authorization": f"Bearer {service_key}",
                            "Content-Type": "application/json",
                        },
                        timeout=5.0,
                    )
                    # Even if the action doesn't exist, the function should respond
                    assert response.status_code in [200, 400, 404]
                    print(f"✅ Edge Function {func_name} is accessible")
                except Exception as e:
                    pytest.fail(f"Edge Function {func_name} not available: {e}")
