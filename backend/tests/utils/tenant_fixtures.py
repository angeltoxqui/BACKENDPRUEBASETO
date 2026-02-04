"""
TODO: Revisar la verdadera importancia de este modulo

Fixtures reutilizables para tests de tenant y autenticación.

Este módulo complementa test_helpers.py con fixtures específicas para
tenant management y autenticación usando los módulos core existentes.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from backend.app.core.client.cookies_management import CookieManager
from backend.app.core.security.tenant_tokens import TenantTokenManager
from backend.app.core.config import get_settings


@pytest.fixture(scope="session")
def test_settings():
    """Settings de configuración para tests."""
    return get_settings()


@pytest.fixture
def cookie_manager():
    """CookieManager instance para tests."""
    return CookieManager()


@pytest.fixture
def tenant_token_manager():
    """TenantTokenManager instance para tests."""
    return TenantTokenManager()


@pytest.fixture
def valid_tenant_token(mock_tenant_data, tenant_token_manager):
    """Token tenant válido generado con TenantTokenManager."""
    return tenant_token_manager.generate_tenant_token(
        user_id="test-user-uuid-12345", tenant_id=mock_tenant_data["tenant_id"]
    )


@pytest.fixture
def expired_tenant_token(mock_tenant_data, tenant_token_manager):
    """Token tenant expirado para tests de validación."""
    # Mock para generar token expirado
    with patch("backend.app.core.security.tenant_tokens.datetime") as mock_datetime:
        # Simular que el token fue generado hace 4 meses (expirado)
        past_date = datetime.utcnow() - timedelta(days=120)
        mock_datetime.utcnow.return_value = past_date

        return tenant_token_manager.generate_tenant_token(
            user_id="test-user-uuid-12345", tenant_id=mock_tenant_data["tenant_id"]
        )


@pytest.fixture
def mock_request_with_cookies(valid_tenant_token):
    """Mock FastAPI Request con cookies de tenant."""
    mock_request = Mock()
    mock_request.cookies = {
        "tenant_token": valid_tenant_token,
        "session": "mock-session-id",
    }
    mock_request.headers = {
        "Host": "tenant-000001.example.com",
        "User-Agent": "TestClient/1.0",
    }
    return mock_request


@pytest.fixture
def mock_response():
    """Mock FastAPI Response para tests de cookies."""
    mock_response = Mock()
    mock_response.set_cookie = Mock()
    mock_response.delete_cookie = Mock()
    return mock_response


@pytest.fixture
def tenant_test_data():
    """Datos completos de tenant para tests complejos."""
    return {
        "tenant_info": {
            "tenant_id": "tenant_000001",
            "schema_name": "tenant_000001",
            "domain": "tenant-000001.example.com",
            "name": "Restaurante Test",
            "plan": "basic",
            "status": "active",
        },
        "admin_user": {
            "user_id": "admin-uuid-12345",
            "email": "admin@tenant-000001.com",
            "name": "Admin Test",
            "role": "owner",
        },
        "employee_user": {
            "user_id": "employee-uuid-67890",
            "email": "mesero@tenant-000001.com",
            "name": "Mesero Test",
            "role": "mesero",
        },
        "test_products": [
            {
                "id": 1,
                "nombre": "Hamburguesa Clásica",
                "precio": 15000,
                "ingredientes": [
                    {"insumo_id": 1, "cantidad_requerida": 1},
                    {"insumo_id": 2, "cantidad_requerida": 0.2},
                ],
            }
        ],
        "test_insumos": [
            {
                "id": 1,
                "nombre": "Pan de hamburguesa",
                "stock_actual": 50,
                "unidad_medida": "unidades",
                "costo": 800,
            },
            {
                "id": 2,
                "nombre": "Carne molida",
                "stock_actual": 10,
                "unidad_medida": "kg",
                "costo": 18000,
            },
        ],
    }


@pytest.fixture
def auth_context(tenant_test_data):
    """Contexto de autenticación completo para tests."""
    return {
        "tenant_id": tenant_test_data["tenant_info"]["tenant_id"],
        "user_id": tenant_test_data["admin_user"]["user_id"],
        "role": tenant_test_data["admin_user"]["role"],
        "email": tenant_test_data["admin_user"]["email"],
    }


@pytest.fixture
def edge_function_mocks():
    """Mocks para respuestas de Edge Functions."""
    return {
        "business_operations": {
            "list_insumos": {
                "success": True,
                "data": [
                    {"id": 1, "nombre": "Pan", "stock": 50},
                    {"id": 2, "nombre": "Carne", "stock": 10},
                ],
            },
            "create_producto": {
                "success": True,
                "data": {"id": 123, "nombre": "Hamburguesa Test", "precio": 15000},
            },
        },
        "order_management": {
            "list_orders": {
                "success": True,
                "data": [{"id": 1, "mesa": "Mesa 1", "estado": "abierta"}],
            }
        },
    }


@pytest.fixture
async def setup_test_tenant(tenant_test_data):
    """Setup completo de datos de tenant para integration tests."""
    # En tests reales, esto crearía datos en DB de test
    # Por ahora, mock del setup

    tenant_info = tenant_test_data["tenant_info"]

    # Mock de creación de tenant
    yield {
        "tenant_created": True,
        "schema_name": tenant_info["schema_name"],
        "admin_user_id": tenant_test_data["admin_user"]["user_id"],
        "sample_data_loaded": True,
    }

    # Cleanup después del test
    # En implementación real, limpiaría datos de test
    pass


@pytest.fixture
def performance_expectations():
    """Expectativas de performance para tests."""
    return {
        "tenant_resolution_ms": 50,  # Resolución de tenant < 50ms
        "edge_function_ms": 500,  # Edge Function response < 500ms
        "fastapi_proxy_ms": 100,  # FastAPI proxy overhead < 100ms
        "cache_hit_rate": 0.90,  # 90%+ cache hit rate
    }
