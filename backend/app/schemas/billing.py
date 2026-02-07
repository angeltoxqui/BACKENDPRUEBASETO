# # TODO: REFACTORIZAR SCHEMAS DE FACTURACIÓN
"""Schemas Pydantic para operaciones de facturación electrónica.

Validación de requests/responses para integración con Factus API
y cumplimiento de normativa DIAN Colombia.

Adaptado desde supabase_copy/backend-facturacion a patterns de este proyecto.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# =============================================================================
# BILLING RESOLUTION SCHEMAS
# =============================================================================


class BillingResolutionBase(BaseModel):
    """Base schema para rangos de numeración."""

    factus_id: int = Field(..., description="ID del rango en Factus")
    resolution_number: str | None = Field(None, description="Número de resolución DIAN")
    prefix: str | None = Field(None, max_length=10, description="Prefijo (ej: SETT)")
    number_from: int = Field(0, description="Número inicial del rango")
    number_to: int = Field(0, description="Número final del rango")
    current_number: int = Field(0, description="Consecutivo actual")
    resolution_date: date | None = None
    expiration_date: date | None = None
    technical_key: str | None = Field(None, max_length=255)
    is_active: bool = Field(False, description="Solo uno activo por tenant")
    is_expired: bool = False


class BillingResolutionCreate(BillingResolutionBase):
    """Request para crear un rango de numeración."""

    tenant_id: int = Field(..., ge=1)


class BillingResolutionUpdate(BaseModel):
    """Request para actualizar un rango."""

    current_number: int | None = None
    is_active: bool | None = None
    is_expired: bool | None = None
    last_synced_at: datetime | None = None


class BillingResolutionResp(BillingResolutionBase):
    """Response de rango de numeración."""

    id: int
    tenant_id: int
    last_synced_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None

    # Computed properties
    remaining_numbers: int = Field(0, description="Números restantes")
    usage_percentage: float = Field(0.0, description="Porcentaje de uso")

    model_config = ConfigDict(from_attributes=True)


class BillingResolutionList(BaseModel):
    """Lista de rangos de numeración."""

    items: list[BillingResolutionResp]
    total: int
    active_range: BillingResolutionResp | None = None


# =============================================================================
# INVOICE SCHEMAS
# =============================================================================


class InvoiceItemCreate(BaseModel):
    """Item de factura (producto/servicio)."""

    description: str = Field(..., min_length=1, max_length=500)
    quantity: Decimal = Field(..., gt=0, decimal_places=2)
    unit_price: Decimal = Field(..., ge=0, decimal_places=2)
    discount: Decimal = Field(Decimal("0.00"), ge=0, decimal_places=2)
    tax_rate: Decimal = Field(
        Decimal("19.00"), ge=0, le=100, description="IVA en Colombia típicamente 19%"
    )

    @property
    def subtotal(self) -> Decimal:
        """Calculate subtotal before tax."""
        return (self.quantity * self.unit_price) - self.discount

    @property
    def tax_amount(self) -> Decimal:
        """Calculate tax amount."""
        return self.subtotal * (self.tax_rate / Decimal("100"))

    @property
    def total(self) -> Decimal:
        """Calculate total with tax."""
        return self.subtotal + self.tax_amount


class InvoiceCustomer(BaseModel):
    """Información del cliente para factura."""

    nit: str = Field(..., min_length=1, description="NIT o documento de identidad")
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str | None = Field(None, max_length=50)
    address: str | None = Field(None, max_length=500)
    city: str | None = Field(None, max_length=100)


class InvoiceCreate(BaseModel):
    """Request para crear una factura."""

    order_reference: str = Field(..., description="ID de la orden del POS/restaurante")
    billing_resolution_id: int = Field(..., description="ID del rango activo")
    customer: InvoiceCustomer
    items: list[InvoiceItemCreate] = Field(..., min_length=1)
    payment_method: str = Field(
        ...,
        description="Método de pago: efectivo, tarjeta, transferencia, nequi",
    )
    observation: str | None = Field(None, max_length=1000)


class InvoiceResp(BaseModel):
    """Response de factura."""

    id: int
    number: str
    cufe: str | None = None
    factus_id: int | None = None
    tenant_id: int
    billing_resolution_id: int | None = None
    order_reference: str
    total: Decimal
    status: str
    document_type: str
    related_invoice_id: int | None = None
    pdf_url: str | None = None
    xml_url: str | None = None
    qr_url: str | None = None
    created_at: datetime
    validated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class InvoiceList(BaseModel):
    """Lista de facturas."""

    items: list[InvoiceResp]
    total: int
    page: int = 1
    page_size: int = 20


class InvoiceStatusUpdate(BaseModel):
    """Update de estado de factura."""

    status: str = Field(..., description="CREATED, VALIDATED, ERROR, ANNULLED")
    validated_at: datetime | None = None
    cufe: str | None = None
    pdf_url: str | None = None
    xml_url: str | None = None
    qr_url: str | None = None
    api_response: Any | None = None


# =============================================================================
# CREDIT NOTE SCHEMAS
# =============================================================================


class CreditNoteCreate(BaseModel):
    """Request para crear nota crédito (anulación)."""

    invoice_number: str = Field(..., description="Número de la factura a anular")
    reason_code: str = Field("2", description="Código DIAN (2=Anulación por error)")
    description: str = Field(
        ..., min_length=5, max_length=500, description="Motivo de la anulación"
    )


class CreditNoteResp(BaseModel):
    """Response de nota crédito."""

    invoice: InvoiceResp
    message: str = "Nota crédito creada exitosamente"


# =============================================================================
# BILLING CONFIG SCHEMAS
# =============================================================================


class BillingConfigBase(BaseModel):
    """Base para configuración de facturación."""

    nit: str | None = Field(None, max_length=20)
    factus_email: str | None = Field(None, max_length=255)
    billing_active: bool = False


class BillingConfigCreate(BillingConfigBase):
    """Request para crear configuración."""

    tenant_id: int = Field(..., ge=1)
    factus_client_id: str = Field(..., min_length=1)
    factus_client_secret: str = Field(..., min_length=1)
    factus_password: str = Field(..., min_length=1)


class BillingConfigUpdate(BaseModel):
    """Request para actualizar configuración."""

    nit: str | None = None
    factus_client_id: str | None = None
    factus_client_secret: str | None = None
    factus_email: str | None = None
    factus_password: str | None = None
    billing_active: bool | None = None


class BillingConfigResp(BillingConfigBase):
    """Response de configuración (sin secretos)."""

    id: int
    tenant_id: int
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class BillingConfigCredentialsStatus(BaseModel):
    """Estado de las credenciales de facturación."""

    has_credentials: bool
    billing_active: bool
    nit: str | None = None
    message: str | None = None


# =============================================================================
# FACTUS API INTEGRATION SCHEMAS
# =============================================================================


class FactusTokenResponse(BaseModel):
    """Response del endpoint de autenticación Factus."""

    access_token: str
    token_type: str = "Bearer"
    expires_in: int


class FactusInvoiceResponse(BaseModel):
    """Response genérica de Factus API."""

    success: bool
    message: str | None = None
    data: Any | None = None
    errors: list[str] | None = None


class SyncRangesResponse(BaseModel):
    """Response de sincronización de rangos."""

    success: bool
    message: str
    synced_count: int = 0
    active_range: BillingResolutionResp | None = None


# =============================================================================
# BULK OPERATIONS
# =============================================================================


class BulkInvoiceCreate(BaseModel):
    """Request para crear múltiples facturas."""

    invoices: list[InvoiceCreate] = Field(..., min_length=1, max_length=100)


class BulkInvoiceResponse(BaseModel):
    """Response de creación masiva."""

    success: int
    failed: int
    invoices: list[InvoiceResp]
    errors: list[dict[str, Any]] = []
