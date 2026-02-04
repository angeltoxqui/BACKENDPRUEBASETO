"""
Integration tests para endpoints FastAPI y autenticación.
Valida integración completa entre FastAPI, middleware y Supabase.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from backend.main import app


class TestFastAPIAuthIntegration:
    """Integration tests for FastAPI auth endpoints and middleware."""

    @pytest.mark.integration
    def test_protected_endpoint_without_auth(self):
        """
        Este test comprueba que los endpoints
        protegidos rechazan requests sin autenticación.
        """
        client = TestClient(app)

        # Test superadmin endpoint
        response = client.get("/api/super-admin/stores")
        assert response.status_code == 401

        # Test tenant endpoint
        response = client.get("/api/tenant-users")
        assert response.status_code == 401

    @pytest.mark.integration
    def test_tenant_endpoint_without_tenant_header(self):
        """
        Este test verifica que los endpoints de tenant
        requieren el header X-Tenant-ID.
        """
        client = TestClient(app)

        # Verifica que el endpoint de tenant falla sin header
        with patch("backend.app.core.security.get_current_user") as mock_user:
            mock_user.return_value = {"sub": "user-uuid", "role": "admin"}

            # Sin tenant header
            response = client.get("/api/tenaqnt-users")
            assert response.status_code == 400

            # Con tenant header inválido
            headers = {"X-Tenant-ID": "invalid-tenant"}
            response = client.get("/api/tenant-users", headers=headers)
            assert response.status_code == 400

    @pytest.mark.integration
    def test_superadmin_endpoint_with_tenant_header_rejected(self):
        """
        Test superadmin endpoints reject X-Tenant-ID header.
        """
        client = TestClient(app)

        # Mock valid superadmin JWT with tenant header (should fail)
        with patch("backend.app.core.security.get_current_user") as mock_user:
            mock_user.return_value = {"sub": "superadmin-uuid", "role": "superadmin"}

            headers = {"X-Tenant-ID": "tenant_000001"}
            response = client.get("/api/super-admin/stores", headers=headers)
            assert response.status_code == 400
            assert "cannot include X-Tenant-ID header" in response.json()["detail"]

    @pytest.mark.integration
    def test_middleware_security_headers(self):
        """
        Este test verifica que el middleware seguridad
        agregue adecuadamente los headers.
        """
        client = TestClient(app)

        # Test CORS headers
        response = client.options("/api/health")
        assert "access-control-allow-origin" in response.headers

        # Test security headers
        response = client.get("/api/health")
        assert "x-frame-options" in response.headers
        assert "x-xss-protection" in response.headers
        # Verify basic security headers if configured
        # assert "x-content-type-options" in response.headers

    @pytest.mark.integration
    def test_auth_context_validation_integration(self):
        """
        Este test verifica la integración de la validación
        del contexto de autenticación a través de los endpoints.
        """
        client = TestClient(app)

        # Test valid superadmin context
        with patch("backend.app.core.security.get_current_user") as mock_user:
            mock_user.return_value = {"sub": "superadmin-uuid", "role": "superadmin"}

            # Should pass auth context validation
            response = client.get("/api/super-admin/stores")
            # Will fail at next layer (actual implementation) but context should be valid
            assert response.status_code != 400  # Not context validation error

    @pytest.mark.integration
    def test_payload_builder_integration_through_endpoints(self):
        """
        Este tests verifica que el constructor de payloads
        funcione correctamente a través de los endpoints protegidos.
        """
        client = TestClient(app)

        # Mock authenticated superadmin
        with patch("backend.app.core.security.get_current_user") as mock_user:
            with patch(
                "backend.app.core.client.edge_function_helper.EdgeFunctionHelper.call_edge_function"
            ) as mock_edge:
                mock_user.return_value = {
                    "sub": "superadmin-uuid",
                    "role": "superadmin",
                }
                mock_edge.return_value = {"stores": []}

                # Call superadmin endpoint that uses payload builder
                response = client.get("/api/super-admin/stores")
                assert response.status_code == 200

                # Verify edge function was called with properly built payload
                mock_edge.assert_called_once()
                call_args = mock_edge.call_args

                assert call_args[0][0] == "superadmin_management"  # function name
                payload = call_args[0][1]  # payload
                assert payload["action"] == "list_stores"
                assert payload["user_id"] == "superadmin-uuid"

    @pytest.mark.integration
    def test_error_handling_through_full_stack(self):
        """
        Este test verifica el manejo de errores
        """
        client = TestClient(app)

        # Mock authenticated user but edge function failure
        with patch("backend.app.core.security.get_current_user") as mock_user:
            with patch(
                "backend.app.core.client.edge_function_helper.EdgeFunctionHelper.call_edge_function"
            ) as mock_edge:
                mock_user.return_value = {
                    "sub": "superadmin-uuid",
                    "role": "superadmin",
                }

                # Mock edge function error
                from fastapi import HTTPException

                mock_edge.side_effect = HTTPException(
                    status_code=500, detail="Edge function failed"
                )

                response = client.get("/api/super-admin/stores")
                assert response.status_code == 500
                assert "Edge function failed" in response.json()["detail"]

    @pytest.mark.integration
    def test_request_lifecycle_tracing(self):
        """
        Este test verifica el flujo completo de una request
        protegida a través de middleware, dependencias, validación
        """
        client = TestClient(app)

        # Test request flow:
        # 1. Middleware processes request
        # 2. Auth dependency extracts user
        # 3. Context validation passes
        # 4. Payload building happens
        # 5. Edge function call (mocked)
        # 6. Response returned

        with patch("backend.app.core.security.get_current_user") as mock_user:
            with patch(
                "backend.app.core.client.edge_function_helper.EdgeFunctionHelper.call_edge_function"
            ) as mock_edge:
                mock_user.return_value = {"sub": "tenant-user-uuid", "role": "admin"}
                mock_edge.return_value = {"users": []}

                headers = {"X-Tenant-ID": "tenant_000001"}
                response = client.get("/api/tenant-users", headers=headers)

                # Verify full flow worked
                assert response.status_code == 200

                # Verify edge function called with tenant context
                call_args = mock_edge.call_args
                payload = call_args[0][1]
                assert payload["tenant"] == "tenant_000001"
                assert payload["user_id"] == "tenant-user-uuid"
