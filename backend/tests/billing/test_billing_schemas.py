# TODO: URGENTE REFACTORIZAR ESTE TEST
"""Unit tests para schemas de billing (Pydantic).

Tests de:
- Validación de BillingResolution schemas
- Validación de Invoice schemas
- Validación de BillingConfig schemas
- Edge cases y errores de validación
"""

import pytest
from datetime import date, datetime
from decimal import Decimal
from pydantic import ValidationError

from backend.app.schemas.billing import (
    BillingResolutionCreate,
    BillingResolutionUpdate,
    BillingResolutionResp,
    InvoiceItemCreate,
    InvoiceCustomer,
    InvoiceCreate,
    InvoiceResp,
    InvoiceStatusUpdate,
    CreditNoteCreate,
    BillingConfigCreate,
    BillingConfigUpdate,
    BillingConfigResp,
    FactusTokenResponse,
    SyncRangesResponse,
)


class TestBillingResolutionSchemas:
    """Tests para schemas de BillingResolution."""

    def test_billing_resolution_create_valid(self):
        """Test creación válida de billing resolution."""
        data = {
            "tenant_id": 1,
            "factus_id": 12345,
            "resolution_number": "18764001234567",
            "prefix": "SETT",
            "number_from": 1,
            "number_to": 1000,
            "current_number": 1,
        }

        schema = BillingResolutionCreate(**data)

        assert schema.tenant_id == 1
        assert schema.factus_id == 12345
        assert schema.prefix == "SETT"

    def test_billing_resolution_create_minimal(self):
        """Test creación con campos mínimos."""
        data = {"tenant_id": 1, "factus_id": 12345}

        schema = BillingResolutionCreate(**data)

        assert schema.tenant_id == 1
        assert schema.factus_id == 12345
        assert schema.number_from == 0
        assert schema.number_to == 0

    def test_billing_resolution_update(self):
        """Test update schema."""
        data = {"current_number": 500, "is_active": False}

        schema = BillingResolutionUpdate(**data)

        assert schema.current_number == 500
        assert schema.is_active is False

    def test_billing_resolution_resp_from_dict(self):
        """Test response schema desde dict."""
        data = {
            "id": 10,
            "tenant_id": 1,
            "factus_id": 12345,
            "resolution_number": "18764001234567",
            "prefix": "SETT",
            "number_from": 1,
            "number_to": 1000,
            "current_number": 500,
            "is_active": True,
            "is_expired": False,
            "resolution_date": date.today(),
            "expiration_date": date.today(),
            "technical_key": "key123",
            "last_synced_at": datetime.now(),
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "remaining_numbers": 500,
            "usage_percentage": 49.9,
        }

        schema = BillingResolutionResp(**data)

        assert schema.id == 10
        assert schema.prefix == "SETT"
        assert schema.remaining_numbers == 500


class TestInvoiceSchemas:
    """Tests para schemas de Invoice."""

    def test_invoice_item_create_valid(self):
        """Test creación válida de item de factura."""
        data = {
            "description": "Producto X",
            "quantity": Decimal("2.00"),
            "unit_price": Decimal("10000.00"),
            "discount": Decimal("1000.00"),
            "tax_rate": Decimal("19.00"),
        }

        item = InvoiceItemCreate(**data)

        assert item.description == "Producto X"
        assert item.quantity == Decimal("2.00")
        assert item.subtotal == Decimal("19000.00")  # (2 * 10000) - 1000
        assert item.tax_amount == Decimal("3610.00")  # 19000 * 0.19
        assert item.total == Decimal("22610.00")  # 19000 + 3610

    def test_invoice_item_zero_discount(self):
        """Test item sin descuento."""
        data = {
            "description": "Producto Y",
            "quantity": Decimal("1.00"),
            "unit_price": Decimal("10000.00"),
            "tax_rate": Decimal("19.00"),
        }

        item = InvoiceItemCreate(**data)

        assert item.subtotal == Decimal("10000.00")
        assert item.tax_amount == Decimal("1900.00")
        assert item.total == Decimal("11900.00")

    def test_invoice_customer_valid(self):
        """Test validación de customer."""
        data = {
            "nit": "900123456-7",
            "name": "Cliente Test",
            "email": "cliente@test.com",
            "phone": "+57 300 123 4567",
        }

        customer = InvoiceCustomer(**data)

        assert customer.nit == "900123456-7"
        assert customer.name == "Cliente Test"
        assert customer.email == "cliente@test.com"

    def test_invoice_customer_invalid_email(self):
        """Test email inválido."""
        data = {
            "nit": "900123456-7",
            "name": "Cliente Test",
            "email": "invalid-email",
        }

        with pytest.raises(ValidationError) as exc_info:
            InvoiceCustomer(**data)

        assert "email" in str(exc_info.value).lower()

    def test_invoice_create_valid(self):
        """Test creación válida de factura."""
        data = {
            "order_reference": "ORDER-2024-001",
            "billing_resolution_id": 10,
            "customer": {
                "nit": "900123456-7",
                "name": "Cliente Test",
                "email": "cliente@test.com",
            },
            "items": [
                {
                    "description": "Producto X",
                    "quantity": Decimal("1.00"),
                    "unit_price": Decimal("10000.00"),
                    "tax_rate": Decimal("19.00"),
                }
            ],
            "payment_method": "efectivo",
        }

        invoice = InvoiceCreate(**data)

        assert invoice.order_reference == "ORDER-2024-001"
        assert invoice.billing_resolution_id == 10
        assert len(invoice.items) == 1
        assert invoice.payment_method == "efectivo"

    def test_invoice_create_empty_items(self):
        """Test factura sin items (debe fallar)."""
        data = {
            "order_reference": "ORDER-2024-001",
            "billing_resolution_id": 10,
            "customer": {
                "nit": "900123456-7",
                "name": "Cliente Test",
                "email": "cliente@test.com",
            },
            "items": [],  # vacío
            "payment_method": "efectivo",
        }

        with pytest.raises(ValidationError) as exc_info:
            InvoiceCreate(**data)

        assert "items" in str(exc_info.value).lower()

    def test_invoice_resp_from_dict(self):
        """Test response schema desde dict."""
        data = {
            "id": 123,
            "number": "SETT0001234",
            "cufe": "ABC123DEF456",
            "factus_id": 789,
            "tenant_id": 1,
            "billing_resolution_id": 10,
            "order_reference": "ORDER-2024-001",
            "total": Decimal("150000.00"),
            "status": "VALIDATED",
            "document_type": "INVOICE",
            "related_invoice_id": None,
            "pdf_url": "https://factus.co/invoices/123.pdf",
            "xml_url": "https://factus.co/invoices/123.xml",
            "qr_url": "https://factus.co/invoices/123/qr",
            "created_at": datetime.now(),
            "validated_at": datetime.now(),
        }

        invoice = InvoiceResp(**data)

        assert invoice.id == 123
        assert invoice.number == "SETT0001234"
        assert invoice.status == "VALIDATED"

    def test_invoice_status_update(self):
        """Test update de estado."""
        data = {
            "status": "VALIDATED",
            "validated_at": datetime.now(),
            "cufe": "ABC123DEF456",
        }

        update = InvoiceStatusUpdate(**data)

        assert update.status == "VALIDATED"
        assert update.cufe == "ABC123DEF456"


class TestCreditNoteSchemas:
    """Tests para schemas de Credit Note."""

    def test_credit_note_create_valid(self):
        """Test creación válida de nota crédito."""
        data = {
            "invoice_number": "SETT0001234",
            "reason_code": "2",
            "description": "Error en factura, anulación completa",
        }

        credit_note = CreditNoteCreate(**data)

        assert credit_note.invoice_number == "SETT0001234"
        assert credit_note.reason_code == "2"
        assert len(credit_note.description) >= 5

    def test_credit_note_short_description(self):
        """Test descripción muy corta (debe fallar)."""
        data = {
            "invoice_number": "SETT0001234",
            "reason_code": "2",
            "description": "abc",  # menos de 5 caracteres
        }

        with pytest.raises(ValidationError) as exc_info:
            CreditNoteCreate(**data)

        assert "description" in str(exc_info.value).lower()


class TestBillingConfigSchemas:
    """Tests para schemas de BillingConfig."""

    def test_billing_config_create_valid(self):
        """Test creación válida de config."""
        data = {
            "tenant_id": 1,
            "nit": "900123456-7",
            "factus_client_id": "client_abc123",
            "factus_client_secret": "secret_xyz789",
            "factus_email": "billing@restaurant.com",
            "factus_password": "password123",
            "billing_active": True,
        }

        config = BillingConfigCreate(**data)

        assert config.tenant_id == 1
        assert config.nit == "900123456-7"
        assert config.billing_active is True

    def test_billing_config_update_partial(self):
        """Test update parcial de config."""
        data = {"billing_active": False, "nit": "900999999-9"}

        update = BillingConfigUpdate(**data)

        assert update.billing_active is False
        assert update.nit == "900999999-9"
        assert update.factus_client_id is None

    def test_billing_config_resp_no_secrets(self):
        """Test response no incluye secretos."""
        data = {
            "id": 5,
            "tenant_id": 1,
            "nit": "900123456-7",
            "factus_email": "billing@restaurant.com",
            "billing_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }

        config = BillingConfigResp(**data)

        assert config.id == 5
        assert config.tenant_id == 1
        # No debe tener client_secret ni password
        assert "factus_client_secret" not in config.model_dump()
        assert "factus_password" not in config.model_dump()


class TestFactusIntegrationSchemas:
    """Tests para schemas de integración Factus."""

    def test_factus_token_response(self):
        """Test response de token OAuth2."""
        data = {
            "access_token": "eyJhbGciOi...",
            "token_type": "Bearer",
            "expires_in": 3600,
        }

        token = FactusTokenResponse(**data)

        assert token.access_token.startswith("eyJh")
        assert token.token_type == "Bearer"
        assert token.expires_in == 3600

    def test_sync_ranges_response_success(self):
        """Test response de sincronización exitosa."""
        data = {
            "success": True,
            "message": "Rangos sincronizados correctamente",
            "synced_count": 5,
            "active_range": None,
        }

        sync = SyncRangesResponse(**data)

        assert sync.success is True
        assert sync.synced_count == 5

    def test_sync_ranges_response_failure(self):
        """Test response de sincronización fallida."""
        data = {
            "success": False,
            "message": "Error contactando Factus API",
            "synced_count": 0,
        }

        sync = SyncRangesResponse(**data)

        assert sync.success is False
        assert sync.synced_count == 0


class TestSchemaEdgeCases:
    """Tests de edge cases y validaciones especiales."""

    def test_invoice_item_negative_quantity(self):
        """Test cantidad negativa (debe fallar)."""
        data = {
            "description": "Producto X",
            "quantity": Decimal("-1.00"),  # negativa
            "unit_price": Decimal("10000.00"),
        }

        with pytest.raises(ValidationError) as exc_info:
            InvoiceItemCreate(**data)

        assert "quantity" in str(exc_info.value).lower()

    def test_invoice_item_zero_quantity(self):
        """Test cantidad cero (debe fallar)."""
        data = {
            "description": "Producto X",
            "quantity": Decimal("0.00"),  # cero
            "unit_price": Decimal("10000.00"),
        }

        with pytest.raises(ValidationError) as exc_info:
            InvoiceItemCreate(**data)

        assert "quantity" in str(exc_info.value).lower()

    def test_billing_resolution_invalid_tenant_id(self):
        """Test tenant_id inválido (debe fallar)."""
        data = {"tenant_id": 0, "factus_id": 12345}  # tenant_id debe ser >= 1

        with pytest.raises(ValidationError) as exc_info:
            BillingResolutionCreate(**data)

        assert "tenant_id" in str(exc_info.value).lower()
