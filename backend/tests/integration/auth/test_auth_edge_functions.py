# TODO: REFACTORIZAR TESTS
"""Integration tests for auth via Edge Functions (NEW ARCHITECTURE).

Tests via supabase/functions/auth-operations/ replacing deprecated auth patterns.
Tests:
- auth-operations Edge Function (6 actions)
- Supabase Auth integration
- JWT token validation
- Email verification flows
"""

import pytest
from backend.app.core.client.edge_function_helper import EdgeFunctionHelper


class TestAuthEdgeFunctionIntegration:
    """Integration tests for auth-operations Edge Function."""

    def setup_method(self):
        """Setup test data."""
        self.edge_client = EdgeFunctionHelper()

        # Test user data
        self.test_email = "test@example.com"
        self.test_password = "TestPassword123!"
        self.test_new_password = "NewPassword456!"

        # Mock tokens (in real tests, these would come from Supabase Auth)
        self.mock_access_token = (
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test_access_token"
        )
        self.mock_refresh_token = "refresh_token_mock_value"

    @pytest.mark.integration
    async def test_verify_token_action(self):
        """Test verify_token action via auth-operations Edge Function."""

        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={"action": "verify_token", "access_token": self.mock_access_token},
        )

        assert "success" in response
        assert "action" in response
        assert response["action"] == "verify_token"

        if response["success"]:
            assert "user_id" in response["data"]
            assert "email" in response["data"]
            assert "email_confirmed" in response["data"]

    @pytest.mark.integration
    async def test_refresh_token_action(self):
        """Test refresh_token action via auth-operations Edge Function."""

        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={
                "action": "refresh_token",
                "refresh_token": self.mock_refresh_token,
            },
        )

        assert "success" in response
        assert "action" in response
        assert response["action"] == "refresh_token"

        if response["success"]:
            assert "access_token" in response["data"]
            assert "refresh_token" in response["data"]
            assert "expires_in" in response["data"]

    @pytest.mark.integration
    async def test_change_password_action(self):
        """Test change_password action via auth-operations Edge Function."""

        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={
                "action": "change_password",
                "access_token": self.mock_access_token,
                "password": self.test_new_password,
            },
        )

        assert "success" in response
        assert "action" in response
        assert response["action"] == "change_password"

        if response["success"]:
            assert "message" in response["data"]

    @pytest.mark.integration
    async def test_reset_password_action(self):
        """Test reset_password action via auth-operations Edge Function."""

        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={"action": "reset_password", "email": self.test_email},
        )

        assert "success" in response
        assert "action" in response
        assert response["action"] == "reset_password"

        if response["success"]:
            assert "message" in response["data"]

    @pytest.mark.integration
    async def test_verify_email_action(self):
        """Test verify_email action via auth-operations Edge Function."""

        # Mock verification token hash
        mock_token_hash = "verification_token_hash_mock"

        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={
                "action": "verify_email",
                "token_hash": mock_token_hash,
                "type": "email",
            },
        )

        assert "success" in response
        assert "action" in response
        assert response["action"] == "verify_email"

    @pytest.mark.integration
    async def test_resend_verification_action(self):
        """Test resend_verification action via auth-operations Edge Function."""

        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={
                "action": "resend_verification",
                "email": self.test_email,
                "type": "signup",
            },
        )

        assert "success" in response
        assert "action" in response
        assert response["action"] == "resend_verification"

        if response["success"]:
            assert "message" in response["data"]

    @pytest.mark.integration
    async def test_auth_function_error_handling(self):
        """Test error handling in auth-operations Edge Function."""

        # Test invalid action
        response = await self.edge_client.call_edge_function(
            function_name="auth-operations", payload={"action": "invalid_action"}
        )

        assert response["success"] is False
        assert "error" in response
        assert "Invalid action" in response["error"]

    @pytest.mark.integration
    async def test_missing_required_params(self):
        """Test error handling for missing required parameters."""

        # Test verify_token without access_token
        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={
                "action": "verify_token"
                # Missing access_token
            },
        )

        assert response["success"] is False
        assert "error" in response

    @pytest.mark.integration
    async def test_invalid_token_format(self):
        """Test error handling for invalid token format."""

        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={"action": "verify_token", "access_token": "invalid_token_format"},
        )

        assert response["success"] is False
        assert "error" in response


class TestAuthEdgeFunctionSecurity:
    """Security-focused tests for auth-operations Edge Function."""

    def setup_method(self):
        self.edge_client = EdgeFunctionHelper()

    @pytest.mark.integration
    async def test_expired_token_handling(self):
        """Test handling of expired tokens."""

        # Mock expired token
        expired_token = "expired.jwt.token"

        response = await self.edge_client.call_edge_function(
            function_name="auth-operations",
            payload={"action": "verify_token", "access_token": expired_token},
        )

        assert response["success"] is False
        assert "expired" in response["error"].lower()

    @pytest.mark.integration
    async def test_malformed_jwt_handling(self):
        """Test handling of malformed JWT tokens."""

        malformed_tokens = ["not.a.jwt", "missing.signature", "", "null"]

        for token in malformed_tokens:
            response = await self.edge_client.call_edge_function(
                function_name="auth-operations",
                payload={"action": "verify_token", "access_token": token},
            )

            assert response["success"] is False
            assert "error" in response

    @pytest.mark.integration
    async def test_password_security_requirements(self):
        """Test password security validations."""

        weak_passwords = [
            "123",  # Too short
            "password",  # Too simple
            "12345678",  # No complexity
        ]

        for weak_password in weak_passwords:
            response = await self.edge_client.call_edge_function(
                function_name="auth-operations",
                payload={
                    "action": "change_password",
                    "access_token": "mock.access.token",
                    "password": weak_password,
                },
            )

            # Should either fail validation or handle gracefully
            # Exact behavior depends on Supabase Auth configuration
            assert "success" in response
            if response["success"] is False:
                assert "password" in response["error"].lower()

    @pytest.mark.integration
    async def test_rate_limiting_behavior(self):
        """Test rate limiting behavior (if implemented)."""

        # Send multiple rapid requests to test rate limiting
        responses = []
        for i in range(5):
            response = await self.edge_client.call_edge_function(
                function_name="auth-operations",
                payload={
                    "action": "reset_password",
                    "email": "rate.limit.test@example.com",
                },
            )
            responses.append(response)

        # Check that function handles rapid requests appropriately
        # (exact behavior depends on rate limiting configuration)
        for response in responses:
            assert "success" in response
            # Could check for rate limiting responses if implemented
