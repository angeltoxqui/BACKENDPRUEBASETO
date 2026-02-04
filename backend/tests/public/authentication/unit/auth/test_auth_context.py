"""
Unit tests para AuthContextValidator y PayloadBuilder.
Valida lógica de validación de contexto y construcción de payloads.
"""

import pytest
from unittest.mock import Mock
from fastapi import HTTPException

from backend.app.core.security.auth_context import (
    AuthContextValidator,
    PayloadBuilder,
    ensure_superadmin_context,
    ensure_tenant_context,
)


class TestAuthContextValidator:
    """Unit tests for AuthContextValidator - validation logic only."""

    def test_validate_superadmin_context_success(self):
        """Superadmin context validation passes with correct user and no tenant header."""
        mock_request = Mock()
        mock_request.headers.get.return_value = None  # No X-Tenant-ID header

        user = {"role": "superadmin", "sub": "superadmin-uuid"}

        # Should not raise exception
        AuthContextValidator.validate_superadmin_context(user, mock_request)
        mock_request.headers.get.assert_called_once_with("X-Tenant-ID")

    def test_validate_superadmin_context_fails_with_tenant_header(self):
        """Superadmin context validation fails when X-Tenant-ID header is present."""
        mock_request = Mock()
        mock_request.headers.get.return_value = "tenant_000001"  # X-Tenant-ID present

        user = {"role": "superadmin", "sub": "superadmin-uuid"}

        with pytest.raises(HTTPException) as exc_info:
            AuthContextValidator.validate_superadmin_context(user, mock_request)

        assert exc_info.value.status_code == 400
        assert "cannot include X-Tenant-ID header" in exc_info.value.detail

    def test_validate_superadmin_context_fails_with_wrong_role(self):
        """Superadmin context validation fails when user is not superadmin."""
        mock_request = Mock()
        mock_request.headers.get.return_value = None

        user = {"role": "admin", "sub": "regular-user-uuid"}  # Not superadmin

        with pytest.raises(HTTPException) as exc_info:
            AuthContextValidator.validate_superadmin_context(user, mock_request)

        assert exc_info.value.status_code == 403
        assert "superadmin privileges" in exc_info.value.detail

    def test_validate_tenant_context_success(self):
        """Tenant context validation passes with correct headers."""
        mock_request = Mock()
        mock_request.headers.get.return_value = "tenant_000001"

        user = {"role": "admin", "sub": "user-uuid"}

        result = AuthContextValidator.validate_tenant_context(user, mock_request)
        assert result == "tenant_000001"

    def test_validate_tenant_context_fails_missing_header(self):
        """Tenant context validation fails when X-Tenant-ID header missing."""
        mock_request = Mock()
        mock_request.headers.get.return_value = None  # Missing X-Tenant-ID

        user = {"role": "admin", "sub": "user-uuid"}

        with pytest.raises(HTTPException) as exc_info:
            AuthContextValidator.validate_tenant_context(user, mock_request)

        assert exc_info.value.status_code == 400
        assert "require X-Tenant-ID header" in exc_info.value.detail

    def test_validate_tenant_context_fails_mismatch(self):
        """Tenant context validation fails when required tenant doesn't match."""
        mock_request = Mock()
        mock_request.headers.get.return_value = "tenant_000001"

        user = {"role": "admin", "sub": "user-uuid"}

        with pytest.raises(HTTPException) as exc_info:
            AuthContextValidator.validate_tenant_context(
                user, mock_request, "tenant_000002"
            )

        assert exc_info.value.status_code == 400
        assert "mismatch" in exc_info.value.detail


class TestPayloadBuilder:
    """Unit tests for PayloadBuilder - payload construction logic."""

    def test_build_superadmin_payload_basic(self):
        """PayloadBuilder creates correct superadmin payload."""
        payload = PayloadBuilder.build_superadmin_payload(
            action="list_stores", user_id="superadmin-uuid"
        )

        expected = {"action": "list_stores", "user_id": "superadmin-uuid"}
        assert payload == expected

    def test_build_superadmin_payload_with_data(self):
        """PayloadBuilder merges additional data for superadmin payload."""
        additional_data = {"limit": 10, "offset": 0}

        payload = PayloadBuilder.build_superadmin_payload(
            action="list_stores", user_id="superadmin-uuid", data=additional_data
        )

        expected = {
            "action": "list_stores",
            "user_id": "superadmin-uuid",
            "limit": 10,
            "offset": 0,
        }
        assert payload == expected

    def test_build_tenant_payload_basic(self):
        """PayloadBuilder creates correct tenant payload."""
        payload = PayloadBuilder.build_tenant_payload(
            action="list_users", tenant_id="tenant_000001", user_id="user-uuid"
        )

        expected = {
            "action": "list_users",
            "tenant": "tenant_000001",
            "user_id": "user-uuid",
        }
        assert payload == expected

    def test_build_tenant_payload_with_data(self):
        """PayloadBuilder merges additional data for tenant payload."""
        additional_data = {"role": "admin", "email": "test@example.com"}

        payload = PayloadBuilder.build_tenant_payload(
            action="assign_user",
            tenant_id="tenant_000001",
            user_id="user-uuid",
            data=additional_data,
        )

        expected = {
            "action": "assign_user",
            "tenant": "tenant_000001",
            "user_id": "user-uuid",
            "role": "admin",
            "email": "test@example.com",
        }
        assert payload == expected


class TestHelperFunctions:
    """Unit tests for auth context helper functions."""

    def test_ensure_superadmin_context_delegates_correctly(self):
        """ensure_superadmin_context delegates to AuthContextValidator."""
        mock_request = Mock()
        mock_request.headers.get.return_value = None
        user = {"role": "superadmin", "sub": "superadmin-uuid"}

        # Should not raise - delegates to validator
        ensure_superadmin_context(user, mock_request)

    def test_ensure_tenant_context_returns_tenant_id(self):
        """ensure_tenant_context returns tenant ID from validator."""
        mock_request = Mock()
        mock_request.headers.get.return_value = "tenant_000001"
        user = {"role": "admin", "sub": "user-uuid"}

        result = ensure_tenant_context(user, mock_request)
        assert result == "tenant_000001"
