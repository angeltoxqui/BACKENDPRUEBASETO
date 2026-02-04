"""
Fixtures reutilizables para tests del backend.
Centraliza mocks y utilidades comunes que antes estaban duplicadas en conftest.py.
"""

import pytest
from unittest.mock import Mock, patch
from typing import Dict, Any


# Auth Mock Data
@pytest.fixture
def mock_auth_user():
    """Mock tenant user data for auth tests."""
    return {
        "sub": "test-user-uuid-12345",
        "email": "testuser@example.com",
        "role": "admin",
        "tenant_id": "tenant_000001",
    }


@pytest.fixture
def mock_superadmin_user():
    """Mock superadmin user data for auth tests."""
    return {
        "sub": "superadmin-uuid-67890",
        "email": "superadmin@example.com",
        "role": "superadmin",
    }


# Auth Headers
@pytest.fixture
def auth_headers(mock_auth_user):
    """Standard auth headers for tenant user operations."""
    return {
        "Authorization": f"Bearer mock.jwt.token.{mock_auth_user['tenant_id']}.{mock_auth_user['role']}",
        "X-Tenant-ID": mock_auth_user["tenant_id"],
        "Content-Type": "application/json",
    }


@pytest.fixture
def superadmin_headers(mock_superadmin_user):
    """Standard auth headers for superadmin operations."""
    return {
        "Authorization": "Bearer mock.jwt.token.superadmin.global",
        "Content-Type": "application/json",
        # No X-Tenant-ID for superadmin
    }


# Supabase Client Mocks
@pytest.fixture
def mock_supabase_client():
    """Mock Supabase client for unit tests."""
    mock_client = Mock()
    mock_rpc_response = Mock()
    mock_rpc_response.execute.return_value.data = {
        "success": True,
        "tenant_id": "tenant_000001",
    }
    mock_client.rpc.return_value = mock_rpc_response

    with patch(
        "backend.app.core.client.edge_client.get_supabase_client",
        return_value=mock_client,
    ):
        yield mock_client


@pytest.fixture
def mock_request_manager():
    """Mock SupabaseRequestManager for unit tests."""
    with patch(
        "backend.app.core.client.request_management.SupabaseRequestManager"
    ) as mock_class:
        mock_instance = Mock()
        mock_instance.select_apikey.return_value = "mock-service-key-12345"
        mock_class.return_value = mock_instance
        yield mock_instance


# HTTP Mocks
@pytest.fixture
def mock_httpx_client():
    """Mock httpx.AsyncClient for edge function unit tests."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"success": True, "data": []}
    mock_response.text = '{"success": true, "data": []}'

    mock_client = Mock()
    mock_client.__aenter__ = Mock(return_value=mock_client)
    mock_client.__aexit__ = Mock(return_value=None)
    mock_client.post = Mock(return_value=mock_response)

    with patch("httpx.AsyncClient", return_value=mock_client):
        yield mock_client


# Edge Function Test Helpers
def build_mock_edge_response(data: Dict[str, Any], status_code: int = 200) -> Mock:
    """Helper to build mock edge function responses."""
    mock_response = Mock()
    mock_response.status_code = status_code
    mock_response.json.return_value = data
    mock_response.text = str(data)
    return mock_response


def build_mock_rpc_response(data: Any) -> Mock:
    """Helper to build mock RPC responses."""
    mock_response = Mock()
    mock_response.data = data
    mock_execute_response = Mock()
    mock_execute_response.execute.return_value = mock_response
    return mock_execute_response
