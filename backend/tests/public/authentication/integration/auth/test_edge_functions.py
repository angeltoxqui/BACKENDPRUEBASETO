"""
Integration tests para Edge Functions específicas.
Valida comunicación real con Supabase Edge Functions en entorno local.
"""

import pytest
from unittest.mock import patch

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.core.security.auth_context import PayloadBuilder


class TestEdgeFunctionIntegration:
    """Integration tests for Edge Functions - requires Supabase local."""

    @pytest.mark.integration
    async def test_superadmin_management_edge_function(
        self, integration_env, supabase_ready
    ):
        """Test superadmin_management Edge Function with real Supabase."""
        helper = EdgeFunctionHelper

        # Test payload for listing stores
        payload = PayloadBuilder.build_superadmin_payload(
            action="list_stores", user_id="test-superadmin-uuid"
        )

        try:
            result = await helper.call_edge_function("superadmin_management", payload)

            # Should return stores data or empty list
            assert isinstance(result, (list, dict))

        except Exception as e:
            # If Edge Function not deployed locally, skip gracefully
            if "404" in str(e) or "Connection refused" in str(e):
                pytest.skip("Edge Function not available in local Supabase")
            else:
                raise

    @pytest.mark.integration
    async def test_tenant_management_edge_function(
        self, integration_env, supabase_ready
    ):
        """Test tenant_management Edge Function with real Supabase."""
        helper = EdgeFunctionHelper

        # Test payload for listing tenant users
        payload = PayloadBuilder.build_tenant_payload(
            action="list_users", tenant_id="tenant_000001", user_id="test-user-uuid"
        )

        try:
            result = await helper.call_edge_function("tenant_management", payload)

            # Should return users data
            assert isinstance(result, (list, dict))

        except Exception as e:
            if "404" in str(e) or "Connection refused" in str(e):
                pytest.skip("Edge Function not available in local Supabase")
            else:
                raise

    @pytest.mark.integration
    async def test_edge_function_error_handling(self, integration_env, supabase_ready):
        """Test Edge Function error handling with invalid payloads."""
        helper = EdgeFunctionHelper

        # Test with invalid action
        invalid_payload = {"action": "invalid_action", "user_id": "test-user"}

        try:
            with pytest.raises(Exception):  # Should raise HTTPException
                await helper.call_edge_function(
                    "superadmin_management", invalid_payload
                )

        except Exception as e:
            if "404" in str(e) or "Connection refused" in str(e):
                pytest.skip("Edge Function not available in local Supabase")
            else:
                raise


class TestRPCFunctionIntegration:
    """Integration tests for RPC Functions - requires Supabase with RPC functions."""

    @pytest.mark.integration
    async def test_is_superadmin_rpc(self, integration_env, supabase_ready):
        """Test is_superadmin RPC function with real database."""
        helper = EdgeFunctionHelper

        # Test with known non-superadmin user
        params = {"user_id": "non-superadmin-uuid"}

        try:
            result = await helper.call_rpc_function("is_superadmin", params)

            # Should return boolean result
            assert isinstance(result, (bool, list))

        except Exception as e:
            if "Connection refused" in str(e) or "does not exist" in str(e):
                pytest.skip("RPC function not available or database not ready")
            else:
                raise

    @pytest.mark.integration
    async def test_create_store_tenant_rpc(self, integration_env, supabase_ready):
        """Test create_store_tenant RPC function (read-only test)."""
        helper = EdgeFunctionHelper

        # Test RPC exists (without actually creating)
        # Use invalid params to test structure without side effects
        params = {
            "store_name": "",  # Invalid name should fail validation
            "plan": "basic",
            "owner_user_id": "test-uuid",
        }

        try:
            # This should fail validation but confirm RPC exists
            with pytest.raises(Exception):
                await helper.call_rpc_function("create_store_tenant", params)

        except Exception as e:
            if "Connection refused" in str(e) or "does not exist" in str(e):
                pytest.skip("RPC function not available or database not ready")
            # Other errors are expected (validation failures)

    @pytest.mark.integration
    async def test_rpc_function_network_error_handling(self, integration_env):
        """Test RPC function handling when Supabase is unavailable."""
        # Test without supabase_ready fixture to simulate network issues
        helper = EdgeFunctionHelper

        # Mock settings to point to unavailable endpoint
        with patch("backend.app.core.config.get_settings") as mock_settings:
            mock_settings.return_value.SUPABASE_URL = "http://unreachable:54321"

            params = {"test": "value"}

            with pytest.raises(Exception) as exc_info:
                await helper.call_rpc_function("test_rpc", params)

            # Should handle network errors gracefully
            assert "Failed" in str(exc_info.value) or "Connection" in str(
                exc_info.value
            )
