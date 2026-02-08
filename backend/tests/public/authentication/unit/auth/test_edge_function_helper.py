"""
TODO: Verificar necesidad del test.
Unit tests para EdgeFunctionHelper.
Valida lógica de llamadas a Edge Functions y RPC functions.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import httpx

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper


class TestEdgeFunctionHelper:
    """
    Unit tests for EdgeFunctionHelper
    Valida la lógica de llamadas a Edge Functions y RPC functions.
    """

    # Only async test methods need the asyncio mark (strict mode).
    # Sync tests (test_get_function_url, test_get_rpc_url) must NOT be marked.

    @pytest.fixture
    def mock_helper(self):
        """Create EdgeFunctionHelper with mocked dependencies."""
        with (
            patch(
                "backend.app.core.client.edge_function_helper.get_service_auth_headers"
            ) as mock_headers,
            patch(
                "backend.app.core.client.edge_function_helper.get_settings"
            ) as mock_get_settings,
        ):
            mock_headers.return_value = {"Authorization": "Bearer test-token"}
            mock_settings = Mock()
            mock_settings.SUPABASE_URL = "https://test.supabase.co"
            mock_settings.effective_supabase_url = "https://test.supabase.co"
            mock_get_settings.return_value = mock_settings
            yield EdgeFunctionHelper

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient")
    async def test_call_edge_function_success(self, mock_client, mock_helper):
        """call_edge_function returns response data on success."""
        # Mock successful HTTP response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True, "data": {"result": "test"}}

        mock_async_client = AsyncMock()
        mock_async_client.__aenter__.return_value = mock_async_client
        mock_async_client.post.return_value = mock_response
        mock_client.return_value = mock_async_client

        payload = {"action": "test_action", "user_id": "test-user"}

        result = await mock_helper.call_edge_function("test-function", payload)

        assert result == {"result": "test"}
        mock_async_client.post.assert_called_once_with(
            "https://test.supabase.co/functions/v1/test-function",
            json=payload,
            headers={"Authorization": "Bearer test-token"},
            timeout=30.0,
        )

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient")
    async def test_call_edge_function_http_error(self, mock_client, mock_helper):
        """call_edge_function raises HTTPException on HTTP error."""
        # Mock HTTP error response
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"error": "Bad request"}
        mock_response.text = "Bad request"

        mock_async_client = AsyncMock()
        mock_async_client.__aenter__.return_value = mock_async_client
        mock_async_client.post.return_value = mock_response
        mock_client.return_value = mock_async_client

        payload = {"action": "test_action"}

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await mock_helper.call_edge_function("test-function", payload)

        assert exc_info.value.status_code == 400
        assert "Edge function test-function returned 400" in exc_info.value.detail

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient")
    async def test_call_edge_function_network_error(self, mock_client, mock_helper):
        """call_edge_function raises HTTPException on network error."""
        # Mock network error
        mock_async_client = AsyncMock()
        mock_async_client.__aenter__.return_value = mock_async_client
        mock_async_client.post.side_effect = httpx.RequestError("Connection failed")
        mock_client.return_value = mock_async_client

        payload = {"action": "test_action"}

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await mock_helper.call_edge_function("test-function", payload)

        assert exc_info.value.status_code == 500
        assert "Failed to call edge function" in exc_info.value.detail

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient")
    async def test_call_rpc_function_success(self, mock_client, mock_helper):
        """call_rpc_function returns RPC result on success."""
        # Mock successful RPC response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = [{"result": "rpc_success"}]

        mock_async_client = AsyncMock()
        mock_async_client.__aenter__.return_value = mock_async_client
        mock_async_client.post.return_value = mock_response
        mock_client.return_value = mock_async_client

        params = {"param1": "value1", "param2": "value2"}

        result = await mock_helper.call_rpc_function("test_rpc", params)

        assert result == [{"result": "rpc_success"}]
        mock_async_client.post.assert_called_once_with(
            "https://test.supabase.co/rest/v1/rpc/test_rpc",
            json=params,
            headers={"Authorization": "Bearer test-token"},
            timeout=30.0,
        )

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient")
    async def test_call_rpc_function_error(self, mock_client, mock_helper):
        """call_rpc_function raises HTTPException on RPC error."""
        # Mock RPC error response
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.json.return_value = {"error": "RPC failed"}
        mock_response.text = "Internal server error"

        mock_async_client = AsyncMock()
        mock_async_client.__aenter__.return_value = mock_async_client
        mock_async_client.post.return_value = mock_response
        mock_client.return_value = mock_async_client

        params = {"param1": "value1"}

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await mock_helper.call_rpc_function("test_rpc", params)

        assert exc_info.value.status_code == 500
        assert "RPC function test_rpc failed" in exc_info.value.detail

    @patch("backend.app.core.client.edge_function_helper.get_settings")
    def test_get_function_url(self, mock_get_settings, mock_helper):
        """get_function_url constructs correct URL."""
        mock_settings = Mock()
        mock_settings.SUPABASE_URL = "https://test.supabase.co"
        mock_get_settings.return_value = mock_settings

        url = mock_helper._get_function_url("my-function")
        assert url == "https://test.supabase.co/functions/v1/my-function"

    @patch("backend.app.core.client.edge_function_helper.get_settings")
    def test_get_rpc_url(self, mock_get_settings, mock_helper):
        """get_rpc_url constructs correct URL."""
        mock_settings = Mock()
        mock_settings.SUPABASE_URL = "https://test.supabase.co"
        mock_get_settings.return_value = mock_settings

        url = mock_helper._get_rpc_url("my_rpc")
        assert url == "https://test.supabase.co/rest/v1/rpc/my_rpc"
