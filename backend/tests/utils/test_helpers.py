"""
TODO: Revisar la verdadera importancia de este modulo
Test utilities reutilizables para SETOI Backend.

Este módulo provee funciones helper para tests que evitan duplicación de código
y integran con el cliente Supabase y sistema de cookies existentes.
"""

import pytest
import httpx
from typing import Dict, Any, Optional

from backend.app.core.client.edge_client import get_supabase_client
from backend.app.core.config import get_settings


class TestHelpers:
    """Helpers reutilizables para tests del backend."""

    @staticmethod
    def get_auth_headers(tenant_id: str = None, role: str = "admin") -> Dict[str, str]:
        """
        Genera headers estándar para autenticación.

        Args:
            tenant_id: ID del tenant (ej: "tenant_000001"). None para superadmin global.
            role: Rol del usuario (admin, owner, employee, superadmin)

        Returns:
            Dict con headers Authorization y opcionalmente X-Tenant-ID
        """
        if role == "superadmin":
            # Superadmin no tiene tenant específico - opera globalmente
            mock_token = "mock.jwt.token.superadmin.global"
            return {
                "Authorization": f"Bearer {mock_token}",
                "Content-Type": "application/json",
                # No X-Tenant-ID para superadmins
            }

        # Para roles con tenant específico
        if not tenant_id:
            raise ValueError(f"tenant_id required for role {role}")

        mock_token = f"mock.jwt.token.{tenant_id}.{role}"

        return {
            "Authorization": f"Bearer {mock_token}",
            "X-Tenant-ID": tenant_id,
            "Content-Type": "application/json",
        }

    @staticmethod
    def get_edge_payload(
        action: str, tenant: str = None, data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Genera payload estándar para llamadas a Edge Functions.

        Args:
            action: Acción a ejecutar (ej: "list_insumos", "create_producto")
            tenant: Tenant ID. None para operaciones globales (superadmin)
            data: Datos específicos de la acción

        Returns:
            Dict con estructura estándar para Edge Functions
        """
        payload = {"action": action}

        # Solo añadir tenant si es proporcionado (no para superadmin global)
        if tenant:
            payload["tenant"] = tenant

        if data:
            payload["data"] = data

        return payload

    @staticmethod
    async def assert_fastapi_edge_match(
        fastapi_client: httpx.AsyncClient,
        fastapi_endpoint: str,
        edge_function: str,
        edge_payload: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ):
        """
        Verifica que FastAPI proxy produzca la misma respuesta que Edge Function directa.

        Args:
            fastapi_client: Cliente HTTP para FastAPI
            fastapi_endpoint: Endpoint de FastAPI (ej: "/api/v1/inventory/insumos/")
            edge_function: Nombre de Edge Function (ej: "business_operations")
            edge_payload: Payload para Edge Function
            headers: Headers HTTP opcionales
        """
        settings = get_settings()
        headers = headers or TestHelpers.get_auth_headers("tenant_000001")

        # Llamada a FastAPI proxy
        fastapi_response = await fastapi_client.get(fastapi_endpoint, headers=headers)

        # Llamada directa a Edge Function
        async with httpx.AsyncClient() as edge_client:
            edge_response = await edge_client.post(
                f"{settings.SUPABASE_URL}/functions/v1/{edge_function}",
                json=edge_payload,
                headers={
                    "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                    "Content-Type": "application/json",
                },
            )

        # Verificar igualdad
        assert fastapi_response.status_code == edge_response.status_code, (
            f"Status codes differ: FastAPI={fastapi_response.status_code}, "
            f"Edge={edge_response.status_code}"
        )

        fastapi_data = fastapi_response.json()
        edge_data = edge_response.json()

        assert fastapi_data == edge_data, (
            f"Response data differs:\\nFastAPI: {fastapi_data}\\nEdge: {edge_data}"
        )

        print(f"✅ {fastapi_endpoint} matches {edge_function} response")


# Fixtures reutilizables
@pytest.fixture
def mock_tenant_data():
    """Datos de tenant para tests."""
    return {
        "tenant_id": "tenant_000001",
        "schema_name": "tenant_000001",
        "domain": "tenant-000001.example.com",
        "name": "Test Restaurant",
    }


@pytest.fixture
def auth_headers(mock_tenant_data):
    """Headers de autenticación para tests."""
    return TestHelpers.get_auth_headers(
        tenant_id=mock_tenant_data["tenant_id"], role="admin"
    )


@pytest.fixture
def tenant_token(mock_tenant_data):
    """Token tenant válido para tests usando CookieManager."""
    # TODO: Verificar uso despues
    # cookie_manager = CookieManager()

    # Mock token data
    # TODO: Verificar uso despues
    # token_data = {
    #    "tenant_id": mock_tenant_data["tenant_id"],
    #    "user_id": "test-user-uuid",
    #    "created_at": "2026-02-01T00:00:00Z",
    #    "expires_at": "2026-05-01T00:00:00Z",  # 3 meses
    # }

    # En tests reales, esto vendría del TenantTokenManager
    return "mock.tenant.token.tenant_000001"


@pytest.fixture
def edge_client():
    """Cliente Supabase configurado para tests usando core client existente."""
    return get_supabase_client()


@pytest.fixture
async def fastapi_test_client():
    """Cliente HTTP async para tests de FastAPI."""
    from backend.main import app

    async with httpx.AsyncClient(app=app, base_url="http://test") as client:
        yield client


# Ejemplo de uso en tests
class TestEdgeIntegration:
    """Ejemplo de tests usando utilities reutilizables."""

    async def test_inventory_list_match(
        self, fastapi_test_client, auth_headers, mock_tenant_data
    ):
        """Test que FastAPI inventory list = Edge Function business_operations."""

        edge_payload = TestHelpers.get_edge_payload(
            action="list_insumos", tenant=mock_tenant_data["tenant_id"]
        )

        await TestHelpers.assert_fastapi_edge_match(
            fastapi_client=fastapi_test_client,
            fastapi_endpoint="/api/v1/inventory/insumos/",
            edge_function="business_operations",
            edge_payload=edge_payload,
            headers=auth_headers,
        )

    async def test_product_creation_match(
        self, fastapi_test_client, auth_headers, mock_tenant_data
    ):
        """Test que FastAPI product creation = Edge Function business_operations."""

        product_data = {
            "nombre": "Hamburguesa Test",
            "precio": 15000,
            "ingredientes": [{"insumo_id": 1, "cantidad_requerida": 1}],
        }

        edge_payload = TestHelpers.get_edge_payload(
            action="create_producto",
            tenant=mock_tenant_data["tenant_id"],
            data=product_data,
        )

        # Test POST request
        fastapi_response = await fastapi_test_client.post(
            "/api/v1/inventory/productos/", json=product_data, headers=auth_headers
        )

        # Compare with direct Edge Function call
        settings = get_settings()
        async with httpx.AsyncClient() as client:
            edge_response = await client.post(
                f"{settings.SUPABASE_URL}/functions/v1/business_operations",
                json=edge_payload,
                headers={
                    "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}"
                },
            )

        assert fastapi_response.status_code == edge_response.status_code
        assert fastapi_response.json() == edge_response.json()
        print("✅ Product creation FastAPI ↔ Edge Function match verified")
