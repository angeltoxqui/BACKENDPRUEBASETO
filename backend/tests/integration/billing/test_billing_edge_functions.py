# TODO: REFACTORIZAR TESTS
"""Integration tests for billing via Edge Functions (NEW ARCHITECTURE).

Tests via supabase/functions/billing-operations/ replacing SQLAlchemy model tests.
Tests:
- billing-operations Edge Function (9 actions)
- Tenant schema isolation
- DIAN compliance validation
- Factus API integration (mocked)
"""

import pytest
from decimal import Decimal
from datetime import date, timedelta

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.schemas.billing import (
    BillingConfigCreate,
    BillingResolutionCreate,
    InvoiceCreate,
    InvoiceCustomer,
    InvoiceItemCreate,
)


class TestBillingEdgeFunctionIntegration:
    """Integration tests for billing-operations Edge Function."""

    def setup_method(self):
        """Setup test data."""
        self.edge_client = EdgeFunctionHelper()
        self.test_tenant_id = 1

        # Test billing config data
        self.test_billing_config = BillingConfigCreate(
            company_name="Test Store",
            nit="900123456",
            address="Test Address 123",
            phone="+57 1 234 5678",
            email="billing@test.com",
            auto_invoice_on_order_complete=True,
            factus_credentials={
                "username": "test_username",
                "password": "test_password",
                "environment": "sandbox",
            },
        )

        # Test resolution data
        self.test_resolution = BillingResolutionCreate(
            resolution_number="RES001",
            resolution_date=date.today(),
            prefix="FAC",
            range_start=1,
            range_end=1000,
            valid_from=date.today(),
            valid_until=date.today() + timedelta(days=365),
            technical_key="DIAN123456",
            set_key="SET789",
        )

        # Test invoice data
        self.test_invoice = InvoiceCreate(
            customer=InvoiceCustomer(
                name="Cliente Test",
                nit="12345678",
                email="cliente@test.com",
                address="Dirección Test",
            ),
            items=[
                InvoiceItemCreate(
                    description="Producto Test",
                    quantity=Decimal("2.00"),
                    unit_price=Decimal("25000.00"),
                    tax_rate=Decimal("19.00"),
                )
            ],
            payment_method="cash",
            payment_due_date=date.today() + timedelta(days=30),
        )

    @pytest.mark.integration
    async def test_billing_config_crud_via_edge_function(self):
        """Test billing config CRUD via billing-operations Edge Function."""

        # Test update_config action
        config_response = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={
                "action": "update_config",
                "tenant_id": self.test_tenant_id,
                "config": self.test_billing_config.model_dump(),
            },
        )

        assert config_response["success"] is True
        assert config_response["action"] == "update_config"
        assert "billing_config" in config_response["data"]

        # Test get_config action
        get_response = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={"action": "get_config", "tenant_id": self.test_tenant_id},
        )

        assert get_response["success"] is True
        assert get_response["action"] == "get_config"
        config_data = get_response["data"]["billing_config"]
        assert config_data["company_name"] == self.test_billing_config.company_name
        assert config_data["nit"] == self.test_billing_config.nit

    @pytest.mark.integration
    async def test_billing_resolutions_crud_via_edge_function(self):
        """Test billing resolutions CRUD via billing-operations Edge Function."""

        # Test create_resolution action
        create_response = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={
                "action": "create_resolution",
                "tenant_id": self.test_tenant_id,
                "resolution": self.test_resolution.model_dump(),
            },
        )

        assert create_response["success"] is True
        assert create_response["action"] == "create_resolution"
        resolution_data = create_response["data"]["billing_resolution"]
        assert resolution_data["resolution_number"] == "RES001"
        assert resolution_data["prefix"] == "FAC"

        # Test list_resolutions action
        list_response = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={
                "action": "list_resolutions",
                "tenant_id": self.test_tenant_id,
                "is_active": True,
            },
        )

        assert list_response["success"] is True
        assert list_response["action"] == "list_resolutions"
        assert len(list_response["data"]["billing_resolutions"]) >= 1

    @pytest.mark.integration
    async def test_invoices_crud_via_edge_function(self):
        """Test invoices CRUD via billing-operations Edge Function."""

        # Test create_invoice action (will use mock for Factus API)
        invoice_response = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={
                "action": "create_invoice",
                "tenant_id": self.test_tenant_id,
                "invoice": self.test_invoice.model_dump(),
            },
        )

        assert invoice_response["success"] is True
        assert invoice_response["action"] == "create_invoice"
        invoice_data = invoice_response["data"]["invoice"]
        assert invoice_data["customer"]["name"] == "Cliente Test"
        assert invoice_data["total"] > 0

        # Test list_invoices action
        list_response = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={
                "action": "list_invoices",
                "tenant_id": self.test_tenant_id,
                "limit": 20,
                "offset": 0,
            },
        )

        assert list_response["success"] is True
        assert list_response["action"] == "list_invoices"
        assert "invoices" in list_response["data"]

    @pytest.mark.integration
    async def test_tenant_isolation_via_edge_function(self):
        """Test tenant isolation in billing operations."""

        tenant_1_id = 1
        tenant_2_id = 2

        # Create config for tenant 1
        # response_1 = await self.edge_client.call_edge_function(
        #    function_name="billing-operations",
        #    payload={
        #        "action": "update_config",
        #        "tenant_id": tenant_1_id,
        #        "config": {**self.test_billing_config.model_dump(), "company_name": "Tenant 1 Store"}
        #    }
        # )

        # Create config for tenant 2
        # response_2 = await self.edge_client.call_edge_function(
        #    function_name="billing-operations",
        #    payload={
        #        "action": "update_config",
        #        "tenant_id": tenant_2_id,
        #        "config": {**self.test_billing_config.model_dump(), "company_name": "Tenant 2 Store"}
        #    }
        # )

        # Verify tenant 1 can only see its own config
        get_1 = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={"action": "get_config", "tenant_id": tenant_1_id},
        )

        assert get_1["data"]["billing_config"]["company_name"] == "Tenant 1 Store"

        # Verify tenant 2 can only see its own config
        get_2 = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={"action": "get_config", "tenant_id": tenant_2_id},
        )

        assert get_2["data"]["billing_config"]["company_name"] == "Tenant 2 Store"

    @pytest.mark.integration
    async def test_dian_validations_via_edge_function(self):
        """Test DIAN compliance validations via billing operations."""

        # Test invalid NIT format
        invalid_config = self.test_billing_config.model_copy()
        invalid_config.nit = "invalid_nit"

        with pytest.raises(Exception):  # Should raise validation error
            await self.edge_client.call_edge_function(
                function_name="billing-operations",
                payload={
                    "action": "update_config",
                    "tenant_id": self.test_tenant_id,
                    "config": invalid_config.model_dump(),
                },
            )

    @pytest.mark.integration
    async def test_factus_integration_mock(self):
        """Test Factus API integration (mocked) via billing operations."""

        # This test will use the placeholder handlers until Factus API is implemented
        invoice_response = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={
                "action": "create_invoice",
                "tenant_id": self.test_tenant_id,
                "invoice": self.test_invoice.model_dump(),
            },
        )

        # Should succeed with mock data
        assert invoice_response["success"] is True
        invoice_data = invoice_response["data"]["invoice"]

        # Verify CUFE placeholder (will be real when Factus is implemented)
        assert "cufe" in invoice_data
        assert "qr_code_url" in invoice_data
        assert "xml_url" in invoice_data
        assert "pdf_url" in invoice_data


class TestBillingEdgeFunctionErrors:
    """Test error handling in billing-operations Edge Function."""

    def setup_method(self):
        self.edge_client = EdgeFunctionHelper()

    @pytest.mark.integration
    async def test_invalid_action_error(self):
        """Test error handling for invalid action."""

        with pytest.raises(Exception):  # Should raise 400 error
            await self.edge_client.call_edge_function(
                function_name="billing-operations",
                payload={"action": "invalid_action", "tenant_id": 1},
            )

    @pytest.mark.integration
    async def test_missing_tenant_id_error(self):
        """Test error handling for missing tenant_id."""

        with pytest.raises(Exception):  # Should raise 400 error
            await self.edge_client.call_edge_function(
                function_name="billing-operations",
                payload={
                    "action": "get_config"
                    # Missing tenant_id
                },
            )

    @pytest.mark.integration
    async def test_nonexistent_tenant_error(self):
        """Test error handling for nonexistent tenant."""

        response = await self.edge_client.call_edge_function(
            function_name="billing-operations",
            payload={
                "action": "get_config",
                "tenant_id": 99999,  # Should not exist
            },
        )

        # Should handle gracefully (empty config)
        assert response["success"] is True
        assert response["data"]["billing_config"] is None
