# TODO: REFACTORIZAR TESTS
"""Integration tests for billing operations.

Tests billingEdge Function integration with FastAPI backend.
Validates invoice creation, billing resolution management, and DIAN compliance flows.

Phase 5: Billing Integration (PBI-012, PBI-013)
"""

import pytest


@pytest.fixture
def billing_config_data():
    """Sample billing configuration for a tenant."""
    return {
        "nit": "900123456-7",
        "company_name": "Restaurant Test SAS",
        "company_address": "Calle 123 #45-67",
        "company_city": "Bogotá",
        "company_phone": "+57 300 1234567",
        "factus_email": "test@restaurant.com",
        "billing_active": True,
        "auto_invoice_on_order_complete": False,
        "default_payment_method": "cash",
    }


@pytest.fixture
def billing_resolution_data():
    """Sample billing resolution (DIAN authorized range)."""
    return {
        "resolution_number": "18764123456789",
        "resolution_date": "2026-01-15",
        "valid_from": "2026-01-15",
        "valid_until": "2028-01-15",
        "prefix": "SETT",
        "range_start": 1,
        "range_end": 5000,
        "current_number": 0,
        "is_active": True,
        "technical_key": "mock_technical_key_for_testing",
    }


@pytest.fixture
def invoice_data():
    """Sample invoice creation payload."""
    return {
        "customer_name": "Juan Pérez",
        "customer_nit": "123456789-0",
        "customer_email": "juan.perez@example.com",
        "customer_phone": "+57 300 9876543",
        "customer_address": "Carrera 7 #10-20",
        "customer_city": "Bogotá",
        "customer_state": "Cundinamarca",
        "payment_method": "cash",
        "items": [
            {
                "product_name": "Hamburguesa Clásica",
                "quantity": 2,
                "unit_price": 15000.00,
                "discount": 0,
                "tax_rate": 0,
            },
            {
                "product_name": "Papas Fritas",
                "quantity": 1,
                "unit_price": 8000.00,
                "discount": 0,
                "tax_rate": 0,
            },
        ],
        "notes": "Pedido para llevar",
    }


class TestBillingConfigOperations:
    """Test billing configuration management."""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_get_billing_config_not_configured(self, edge_client, test_tenant):
        """Test retrieving billing config for tenant without configuration."""
        payload = {
            "action": "get_config",
            "tenant_id": test_tenant["tenant_id"],
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["has_credentials"] is False
        assert data["data"]["billing_active"] is False

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_update_billing_config(
        self, edge_client, test_tenant, billing_config_data
    ):
        """Test creating/updating billing configuration."""
        # TODO: Implement when update_config handler is ready
        pytest.skip("update_config handler not implemented yet")

        payload = {
            "action": "update_config",
            "tenant_id": test_tenant["tenant_id"],
            "data": billing_config_data,
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["nit"] == billing_config_data["nit"]


class TestBillingResolutionOperations:
    """Test billing resolution (DIAN range) management."""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_list_empty_billing_ranges(self, edge_client, test_tenant):
        """Test listing billing resolutions when none exist."""
        payload = {
            "action": "list_ranges",
            "tenant_id": test_tenant["tenant_id"],
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["ranges"] == []
        assert data["data"]["total"] == 0
        assert data["data"]["active_range"] is None

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_sync_billing_ranges_from_factus(
        self, edge_client, test_tenant, billing_resolution_data
    ):
        """Test synchronizing billing resolutions from Factus API."""
        # TODO: Implement when sync_ranges handler is ready
        pytest.skip("sync_ranges handler not implemented yet")

        payload = {
            "action": "sync_ranges",
            "tenant_id": test_tenant["tenant_id"],
            "data": billing_resolution_data,
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_list_billing_ranges_after_sync(
        self, edge_client, test_tenant, billing_resolution_data
    ):
        """Test listing billing resolutions after syncing."""
        # TODO: Implement after sync_ranges works
        pytest.skip("Depends on sync_ranges implementation")

        # First sync
        sync_payload = {
            "action": "sync_ranges",
            "tenant_id": test_tenant["tenant_id"],
            "data": billing_resolution_data,
        }
        await edge_client.call_function("billing-operations", sync_payload)

        # Then list
        list_payload = {
            "action": "list_ranges",
            "tenant_id": test_tenant["tenant_id"],
        }
        response = await edge_client.call_function("billing-operations", list_payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]["ranges"]) > 0
        assert data["data"]["active_range"] is not None


class TestInvoiceOperations:
    """Test invoice creation and management."""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_list_empty_invoices(self, edge_client, test_tenant):
        """Test listing invoices when none exist."""
        payload = {
            "action": "list_invoices",
            "tenant_id": test_tenant["tenant_id"],
            "data": {"limit": 20},
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["invoices"] == []
        assert data["data"]["total"] == 0

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_create_invoice_without_resolution(
        self, edge_client, test_tenant, invoice_data
    ):
        """Test creating invoice fails when no active billing resolution exists."""
        # TODO: Implement when create_invoice handler validates resolution
        pytest.skip("create_invoice validation not implemented yet")

        payload = {
            "action": "create_invoice",
            "tenant_id": test_tenant["tenant_id"],
            "data": invoice_data,
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert "resolution" in data["message"].lower()

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_create_invoice_with_active_resolution(
        self,
        edge_client,
        test_tenant,
        billing_resolution_data,
        invoice_data,
    ):
        """Test creating invoice successfully with active billing resolution."""
        # TODO: Implement when both sync_ranges and create_invoice are ready
        pytest.skip("Depends on sync_ranges + create_invoice implementation")

        # Setup: Create active resolution
        sync_payload = {
            "action": "sync_ranges",
            "tenant_id": test_tenant["tenant_id"],
            "data": billing_resolution_data,
        }
        await edge_client.call_function("billing-operations", sync_payload)

        # Create invoice
        invoice_payload = {
            "action": "create_invoice",
            "tenant_id": test_tenant["tenant_id"],
            "data": invoice_data,
        }
        response = await edge_client.call_function(
            "billing-operations", invoice_payload
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "invoice_id" in data["data"]
        assert data["data"]["total_amount"] == 38000.00  # (15000*2) + 8000

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_get_invoice_by_id(self, edge_client, test_tenant):
        """Test retrieving specific invoice by ID."""
        # TODO: Implement after create_invoice works
        pytest.skip("Depends on create_invoice implementation")

        # Create invoice first
        # ... (create invoice logic)

        invoice_id = 1  # Mock ID
        payload = {
            "action": "get_invoice",
            "tenant_id": test_tenant["tenant_id"],
            "data": {"invoice_id": invoice_id},
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == invoice_id

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_validate_invoice_with_dian(self, edge_client, test_tenant):
        """Test validating invoice with DIAN through Factus API."""
        # TODO: Implement when validate_invoice handler is ready
        pytest.skip("validate_invoice handler not implemented yet")

        invoice_id = 1  # Mock ID
        payload = {
            "action": "validate_invoice",
            "tenant_id": test_tenant["tenant_id"],
            "data": {"invoice_id": invoice_id},
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestCreditNoteOperations:
    """Test credit note creation (nota crédito)."""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_create_credit_note_for_invoice(self, edge_client, test_tenant):
        """Test creating credit note for an existing invoice."""
        # TODO: Implement when create_credit_note handler is ready
        pytest.skip("create_credit_note handler not implemented yet")

        invoice_id = 1  # Mock ID
        payload = {
            "action": "create_credit_note",
            "tenant_id": test_tenant["tenant_id"],
            "data": {
                "invoice_id": invoice_id,
                "reason": "Devolución de producto",
                "items": [
                    {"item_index": 0, "quantity": 1}  # Return 1 of first item
                ],
            },
        }

        response = await edge_client.call_function("billing-operations", payload)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestBillingIntegrationWithOrders:
    """Test billing integration with orders workflow."""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_auto_invoice_on_order_completion(
        self, edge_client, test_tenant, billing_config_data
    ):
        """Test automatic invoice generation when order is completed."""
        # TODO: Implement after orders + billing integration is ready
        pytest.skip("Orders + billing integration not implemented yet")

        # 1. Enable auto-invoicing in config
        # 2. Create and complete an order
        # 3. Verify invoice was auto-created
        # 4. Verify invoice items match order items


@pytest.mark.integration
class TestBillingValidation:
    """Test billing validation and business rules."""

    @pytest.mark.asyncio
    async def test_cannot_use_expired_resolution(self, edge_client, test_tenant):
        """Test that expired billing resolution cannot be used for invoices."""
        pytest.skip("Resolution expiry validation not implemented yet")

    @pytest.mark.asyncio
    async def test_resolution_number_increments(self, edge_client, test_tenant):
        """Test that invoice numbers increment correctly within resolution range."""
        pytest.skip("Number increment logic not implemented yet")

    @pytest.mark.asyncio
    async def test_cannot_exceed_resolution_range(self, edge_client, test_tenant):
        """Test that invoice creation fails when resolution range is exhausted."""
        pytest.skip("Range exhaustion check not implemented yet")
