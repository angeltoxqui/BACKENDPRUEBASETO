"""
Unit tests para RequestManager y funciones de gestión de requests.
Valida lógica de selección de API keys y construcción de headers.
"""

from unittest.mock import Mock, patch

from backend.app.core.client.request_management import (
    SupabaseRequestManager,
    get_service_auth_headers,
)


class TestSupabaseRequestManager:
    """Unit tests for SupabaseRequestManager - API key selection logic."""

    def test_get_public_api_key_with_anon_key(self):
        """Returns anon key when available for public access."""
        mock_settings = Mock()
        mock_settings.SUPABASE_ANON_KEY = "anon-key-123"
        mock_settings.SUPABASE_SERVICE_ROLE_KEY = "service-key-456"

        with patch(
            "backend.app.core.client.request_management.get_settings",
            return_value=mock_settings,
        ):
            manager = SupabaseRequestManager()
            result = manager.get_public_api_key()

            assert result == "anon-key-123"

    def test_get_public_api_key_fallback_to_service_role(self):
        """Falls back to service role key when anon key not available."""
        mock_settings = Mock()
        mock_settings.SUPABASE_ANON_KEY = None
        mock_settings.SUPABASE_SERVICE_ROLE_KEY = "service-key-456"

        with patch(
            "backend.app.core.client.request_management.get_settings",
            return_value=mock_settings,
        ):
            manager = SupabaseRequestManager()
            result = manager.get_public_api_key()

            assert result == "service-key-456"

    def test_get_service_api_key(self):
        """Returns service role key for privileged access."""
        mock_settings = Mock()
        mock_settings.SUPABASE_SERVICE_ROLE_KEY = "service-key-456"

        with patch(
            "backend.app.core.client.request_management.get_settings",
            return_value=mock_settings,
        ):
            manager = SupabaseRequestManager()
            result = manager.get_service_api_key()

            assert result == "service-key-456"

    def test_build_headers_basic(self):
        """Builds basic headers with API key."""
        mock_settings = Mock()

        with patch(
            "backend.app.core.client.request_management.get_settings",
            return_value=mock_settings,
        ):
            manager = SupabaseRequestManager()
            result = manager.build_headers("test-api-key")

            expected = {"Content-Type": "application/json", "apikey": "test-api-key"}
            assert result == expected

    def test_build_headers_with_authorization(self):
        """Builds headers with authorization token."""
        mock_settings = Mock()

        with patch(
            "backend.app.core.client.request_management.get_settings",
            return_value=mock_settings,
        ):
            manager = SupabaseRequestManager()
            result = manager.build_headers("test-api-key", "Bearer jwt-token")

            expected = {
                "Content-Type": "application/json",
                "apikey": "test-api-key",
                "Authorization": "Bearer jwt-token",
            }
            assert result == expected

    def test_build_headers_with_custom_headers(self):
        """Builds headers merging custom headers."""
        mock_settings = Mock()

        custom_headers = {"X-Custom": "custom-value", "X-Another": "another-value"}

        with patch(
            "backend.app.core.client.request_management.get_settings",
            return_value=mock_settings,
        ):
            manager = SupabaseRequestManager()
            result = manager.build_headers(
                "test-api-key", additional_headers=custom_headers
            )

            expected = {
                "Content-Type": "application/json",
                "apikey": "test-api-key",
                "X-Custom": "custom-value",
                "X-Another": "another-value",
            }
            assert result == expected

    def test_get_supabase_url(self):
        """Returns configured Supabase URL."""
        mock_settings = Mock()
        mock_settings.SUPABASE_URL = "https://test.supabase.co"

        with patch(
            "backend.app.core.client.request_management.get_settings",
            return_value=mock_settings,
        ):
            manager = SupabaseRequestManager()
            result = manager.get_supabase_url()

            assert result == "https://test.supabase.co"


class TestServiceAuthHeaders:
    """Unit tests for get_service_auth_headers function."""

    @patch("backend.app.core.client.request_management.SupabaseRequestManager")
    def test_get_service_auth_headers_basic(self, mock_manager_class):
        """Returns service headers without additional headers."""
        mock_manager = Mock()
        mock_manager.get_service_api_key.return_value = "service-key-123"
        mock_manager.build_headers.return_value = {
            "Authorization": "Bearer service-key-123"
        }
        mock_manager_class.return_value = mock_manager

        result = get_service_auth_headers()

        mock_manager.get_service_api_key.assert_called_once()
        mock_manager.build_headers.assert_called_once_with(
            "service-key-123", additional_headers=None
        )
        assert result == {"Authorization": "Bearer service-key-123"}

    @patch("backend.app.core.client.request_management.SupabaseRequestManager")
    def test_get_service_auth_headers_with_additional(self, mock_manager_class):
        """Returns service headers with additional headers merged."""
        mock_manager = Mock()
        mock_manager.get_service_api_key.return_value = "service-key-123"
        mock_manager.build_headers.return_value = {
            "Authorization": "Bearer service-key-123",
            "X-Custom": "custom-value",
        }
        mock_manager_class.return_value = mock_manager

        additional_headers = {"X-Custom": "custom-value"}
        result = get_service_auth_headers(additional_headers)

        mock_manager.get_service_api_key.assert_called_once()
        mock_manager.build_headers.assert_called_once_with(
            "service-key-123", additional_headers=additional_headers
        )
        assert result == {
            "Authorization": "Bearer service-key-123",
            "X-Custom": "custom-value",
        }
