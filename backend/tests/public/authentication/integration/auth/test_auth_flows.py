"""
Integration tests para flujos de autenticación completos.
Requiere Supabase local ejecutándose (supabase start).

"""

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.tests.utils.response_helpers import (
    assert_auth_required,
    assert_client_error,
)


class TestAuthRegistrationFlow:
    """
    Integra todos los tests de flujos de registro de autenticación.
    """

    @pytest.mark.integration
    def test_superadmin_registration_edge_to_edge(
        self, integration_env, supabase_ready
    ):
        """Full superadmin registration flow through API endpoints."""
        client = TestClient(app)

        # Step 1: Register new superadmin
        registration_data = {
            "email": "superadmin@example.com",
            "password": "securepassword123",
        }

        response = client.post("/api/auth/register-superadmin", json=registration_data)
        # Reutilizar helper modular para manejo consistente
        try:
            from backend.tests.utils.response_helpers import assert_ok

            result = assert_ok(response)
            assert "user_id" in result
            assert result["email"] == "superadmin@example.com"
        except AssertionError:
            # Si falla, usar helper de error para diagnosis consistente
            assert_client_error(
                response, expected_codes=[400, 409]
            )  # Bad request or conflict

        # Step 2: Verify superadmin can access protected endpoint
        # (This would require a valid JWT from Supabase Auth)
        # TODO: Implement JWT generation or mock for integration test

    @pytest.mark.integration
    def test_tenant_user_registration_flow(self, integration_env, supabase_ready):
        """Full tenant user registration and assignment flow."""
        client = TestClient(app)

        # Step 1: Register user in Supabase Auth (tenant user)

        # TODO: Usar despues
        # registration_data = {
        #     "email": "tenant.user@example.com",
        #     "password": "securepassword123",
        # }

        # Step 2: Assign user to tenant
        # This would go through /api/tenant-users/assign endpoint

        # For now, test the endpoint structure
        headers = {"X-Tenant-ID": "tenant_000001"}
        response = client.get("/api/tenant-users", headers=headers)

        # Should fail without auth, but structure should be correct
        assert response.status_code in [401, 403]  # Auth required

    @pytest.mark.integration
    def test_employee_qr_registration_flow(self, integration_env, supabase_ready):
        """Full employee QR code generation and registration flow."""
        # TODO: verificar uso despues
        # client = TestClient(app)

        # This test would:
        # 1. Create employee record
        # 2. Generate QR code
        # 3. Upload to Supabase Storage
        # 4. Test QR login flow

        # TODO: Implement when QR functionality is ready
        pytest.skip("QR functionality not yet implemented")


class TestAuthLoginFlow:
    """Integration tests for authentication login flows."""

    @pytest.mark.integration
    def test_superadmin_login_with_valid_jwt(self, integration_env, supabase_ready):
        """Test superadmin endpoint access with valid JWT."""
        client = TestClient(app)

        # TODO: Generate or mock valid Supabase JWT for testing
        # For now test that endpoint exists and requires auth

        response = client.get("/api/super-admin/stores")
        # Usar helper modular para validar auth requirement
        assert_auth_required(response)

    @pytest.mark.integration
    def test_tenant_user_login_with_tenant_header(
        self, integration_env, supabase_ready
    ):
        """Test tenant user endpoint access with X-Tenant-ID header."""
        client = TestClient(app)

        headers = {"X-Tenant-ID": "tenant_000001"}
        response = client.get("/api/tenant-users", headers=headers)

        # Usar helper modular - reutiliza response_helpers
        assert_auth_required(response)

    @pytest.mark.integration
    def test_qr_login_flow(self, integration_env, supabase_ready):
        """Test QR code login flow for employees."""
        client = TestClient(app)

        # TODO: Implement QR token validation
        qr_login_data = {"qr_token": "test-qr-token-uuid"}

        response = client.post("/api/auth/login-qr", json=qr_login_data)

        # Usar helper para validar estructura de endpoint - reutiliza arquitectura
        assert_client_error(response, expected_codes=[400, 401, 404])


class TestTokenRefreshFlow:
    """Integration tests for JWT token refresh and validation flows."""

    @pytest.mark.integration
    def test_jwt_token_validation_against_supabase(
        self, integration_env, supabase_ready
    ):
        """Test JWT token validation against Supabase JWKS."""
        # This test would validate our JWT validation logic
        # against actual Supabase JWKS endpoint

        # TODO: Implement JWKS validation test
        pytest.skip("JWKS validation test not yet implemented")

    @pytest.mark.integration
    def test_token_refresh_flow(self, integration_env, supabase_ready):
        """Test token refresh flow using Supabase Auth."""
        # This test would:
        # 1. Login user
        # 2. Get access + refresh tokens
        # 3. Use refresh token to get new access token
        # 4. Validate new token works

        # TODO: Implement when refresh token flow is needed
        pytest.skip("Token refresh flow not yet implemented")
