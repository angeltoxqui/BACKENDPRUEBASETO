# PBI-014: Billing Router Integration + Legacy Deprecation

**Epic**: Phase 5 - Billing Integration  
**Priority**: High  
**Effort**: 0.5 días  
**Dependencies**: PBI-013  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Integrar los routers de billing al sistema FastAPI gateway, crear nuevos routers compatibles con la arquitectura auth-first, y marcar los routers legacy como deprecados con comentarios indicando dónde se trasladó la funcionalidad.

### **Dual Objective**
1. **Billing Integration**: Nuevos routers billing que usan Edge Functions
2. **Legacy Deprecation**: Marcar routers obsoletos con comentarios descriptivos

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: Billing Router Integration**
- [ ] Nuevo router `/api/billing` integrado al sistema gateway
- [ ] Router enruta correctamente a billing-operations Edge Function
- [ ] Auth context propagado correctamente a Edge Functions
- [ ] Endpoints compatibles con frontend existente

### **AC-2: Legacy Router Deprecation**
- [ ] Routers obsoletos marcados con comentarios `# DEPRECADO, LOGICA TRASLADADA AL MODULO ... EN ...`
- [ ] Lista completa de routers deprecados documentada
- [ ] Mapeo claro de funcionalidad vieja → nueva ubicación
- [ ] Routers deprecados aún funcionales durante transición

### **AC-3: Gateway Route Configuration**
- [ ] Gateway router configurado para billing endpoints
- [ ] Feature flags para habilitar/deshabilitar billing routing
- [ ] Backward compatibility para transición gradual

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: New Billing Router (1 hour)**

```python
# backend/app/routers/billing.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from backend.app.core.permissions import (
    require_tenant_access,
    require_permissions,
    require_role
)
from backend.app.core.jwt_claims import JWTClaims, TenantPermissions, TenantRole

router = APIRouter(prefix="/api/billing", tags=["Billing"])

# Request/Response Models
class ClientModel(BaseModel):
    nit: str = Field(..., description="NIT del cliente")
    name: str = Field(..., description="Nombre del cliente")
    email: str = Field(..., description="Email del cliente")
    phone: Optional[str] = Field(None, description="Teléfono del cliente")

class ItemModel(BaseModel):
    id: str = Field(..., description="ID del producto/item")
    name: str = Field(..., description="Nombre del producto")
    price: float = Field(..., gt=0, description="Precio unitario")
    quantity: int = Field(..., gt=0, description="Cantidad")

class InvoiceRequest(BaseModel):
    order_id: str = Field(..., description="ID de la orden")
    total: float = Field(..., gt=0, description="Total de la factura")
    payment_method: str = Field(..., description="Método de pago")
    client: ClientModel
    items: List[ItemModel]

class BillingResolutionResponse(BaseModel):
    id: int
    factus_id: int
    resolution_number: Optional[str]
    prefix: Optional[str]
    number_from: Optional[int]
    number_to: Optional[int]
    current_number: Optional[int]
    resolution_date: Optional[str]
    expiration_date: Optional[str]
    is_active: bool
    is_expired: bool
    remaining_numbers: int
    usage_percentage: float
    is_valid: bool

class InvoiceResponse(BaseModel):
    invoice_id: int
    invoice_number: str
    cufe: Optional[str]
    status: str
    pdf_url: Optional[str]
    xml_url: Optional[str]
    qr_url: Optional[str]

# Billing Endpoints
@router.post("/emit", response_model=InvoiceResponse)
@require_permissions(TenantPermissions.ORDERS_COMPLETE)  # Need to complete orders to emit invoices
async def emit_invoice(
    request: InvoiceRequest,
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Emit electronic invoice for completed order.
    Requires ORDERS_COMPLETE permission.
    """
    # NOTE: This endpoint will be intercepted by Gateway middleware
    # and routed to billing-operations Edge Function
    # The actual implementation is handled by the Edge Function
    raise HTTPException(
        status_code=501, 
        detail="This endpoint should be intercepted by Gateway middleware"
    )

@router.get("/resolutions", response_model=List[BillingResolutionResponse])
@require_permissions(TenantPermissions.REPORTS_FINANCIAL)  # Financial reports permission for billing info
async def list_billing_resolutions(
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    List billing resolutions (rangos de numeración) for current tenant.
    Requires REPORTS_FINANCIAL permission.
    """
    # This will be intercepted by Gateway and routed to Edge Function
    raise HTTPException(
        status_code=501,
        detail="This endpoint should be intercepted by Gateway middleware"
    )

@router.post("/resolutions/sync")
@require_role(TenantRole.ADMIN)  # Only admins can sync resolutions
async def sync_billing_resolutions(
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Sync billing resolutions from Factus/DIAN.
    Requires ADMIN role.
    """
    # This will be intercepted by Gateway and routed to Edge Function
    raise HTTPException(
        status_code=501,
        detail="This endpoint should be intercepted by Gateway middleware"
    )

@router.get("/invoices/{invoice_id}")
@require_permissions(TenantPermissions.REPORTS_FINANCIAL)
async def get_invoice(
    invoice_id: int,
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Get invoice details by ID.
    Requires REPORTS_FINANCIAL permission.
    """
    # This will be intercepted by Gateway and routed to Edge Function
    raise HTTPException(
        status_code=501,
        detail="This endpoint should be intercepted by Gateway middleware"
    )

@router.get("/invoices")
@require_permissions(TenantPermissions.REPORTS_SALES, TenantPermissions.REPORTS_FINANCIAL)
async def list_invoices(
    limit: int = 20,
    offset: int = 0,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    List invoices for current tenant with filters.
    Requires REPORTS_SALES or REPORTS_FINANCIAL permission.
    """
    # This will be intercepted by Gateway and routed to Edge Function
    raise HTTPException(
        status_code=501,
        detail="This endpoint should be intercepted by Gateway middleware"
    )

# Health check endpoint (not intercepted)
@router.get("/health")
async def billing_health():
    """Health check for billing router"""
    return {
        "status": "healthy",
        "module": "billing",
        "gateway_intercepted": True,
        "edge_function": "billing-operations"
    }
```

### **Step 2: Deprecate Legacy Routers (1 hour)**

```python
# backend/app/routers/protected/inventory.py
# DEPRECADO, LOGICA TRASLADADA AL MODULO business-operations EN supabase/functions/business-operations/index.ts
# Esta funcionalidad se migró a Edge Functions para mejor rendimiento y escalabilidad
# Usar los nuevos endpoints /api/business/ingredients que son interceptados por el Gateway
# Fecha de deprecación: 6 Feb 2026
# Eliminar después de: 6 Mar 2026

# Original inventory router code continues below...
# (Existing code remains functional during transition)

from fastapi import APIRouter, Depends
import warnings

router = APIRouter(prefix="/api/inventory", tags=["Inventory (DEPRECATED)"])

@router.on_event("startup")
async def deprecation_warning():
    warnings.warn(
        "Inventory router is deprecated. Use /api/business/ingredients instead. "
        "This router will be removed on 6 Mar 2026.",
        DeprecationWarning,
        stacklevel=2
    )

# Rest of existing inventory router code...
```

```python
# backend/app/routers/protected/products.py
# DEPRECADO, LOGICA TRASLADADA AL MODULO business-operations EN supabase/functions/business-operations/index.ts
# Esta funcionalidad se migró a Edge Functions integrada con recetas y control de inventario
# Usar los nuevos endpoints /api/business/products que son interceptados por el Gateway
# Fecha de deprecación: 6 Feb 2026
# Eliminar después de: 6 Mar 2026

from fastapi import APIRouter
import warnings

router = APIRouter(prefix="/api/products", tags=["Products (DEPRECATED)"])

@router.on_event("startup")
async def deprecation_warning():
    warnings.warn(
        "Products router is deprecated. Use /api/business/products instead. "
        "This router will be removed on 6 Mar 2026.",
        DeprecationWarning,
        stacklevel=2
    )

# Rest of existing products router code...
```

```python
# backend/app/routers/protected/cashier.py
# DEPRECADO, LOGICA TRASLADADA AL MODULO billing EN backend/app/routers/billing.py + business-operations
# Esta funcionalidad se dividió en:
# - Operaciones de caja: business-operations Edge Function (/api/business/orders + /api/business/cashier-sessions)
# - Facturación: billing-operations Edge Function (/api/billing/emit)
# Fecha de deprecación: 6 Feb 2026
# Eliminar después de: 6 Mar 2026

from fastapi import APIRouter
import warnings

router = APIRouter(prefix="/api/cashier", tags=["Cashier (DEPRECATED)"])

@router.on_event("startup")
async def deprecation_warning():
    warnings.warn(
        "Cashier router is deprecated. Use /api/business/orders + /api/billing/emit instead. "
        "This router will be removed on 6 Mar 2026.",
        DeprecationWarning,
        stacklevel=2
    )

# Rest of existing cashier router code...
```

```python
# backend/app/routers/protected/orders.py
# DEPRECADO, LOGICA TRASLADADA AL MODULO business-operations EN supabase/functions/business-operations/index.ts
# Esta funcionalidad se migró a Edge Functions con mejor integración de estados y flujo de ordenes
# Usar los nuevos endpoints /api/business/orders que son interceptados por el Gateway
# Fecha de deprecación: 6 Feb 2026
# Eliminar después de: 6 Mar 2026

from fastapi import APIRouter
import warnings

router = APIRouter(prefix="/api/orders", tags=["Orders (DEPRECATED)"])

@router.on_event("startup")
async def deprecation_warning():
    warnings.warn(
        "Orders router is deprecated. Use /api/business/orders instead. "
        "This router will be removed on 6 Mar 2026.",
        DeprecationWarning,
        stacklevel=2
    )

# Rest of existing orders router code...
```

```python
# backend/app/routers/protected/tables.py
# DEPRECADO, LOGICA TRASLADADA AL MODULO business-operations EN supabase/functions/business-operations/index.ts
# Esta funcionalidad se migró a Edge Functions con mejor gestión de estados de mesa
# Usar los nuevos endpoints /api/business/tables que son interceptados por el Gateway
# Fecha de deprecación: 6 Feb 2026
# Eliminar después de: 6 Mar 2026

from fastapi import APIRouter
import warnings

router = APIRouter(prefix="/api/tables", tags=["Tables (DEPRECATED)"])

@router.on_event("startup")
async def deprecation_warning():
    warnings.warn(
        "Tables router is deprecated. Use /api/business/tables instead. "
        "This router will be removed on 6 Mar 2026.",
        DeprecationWarning,
        stacklevel=2
    )

# Rest of existing tables router code...
```

```python
# backend/app/routers/protected/reports.py
# DEPRECADO, LOGICA TRASLADADA AL MODULO reports-generator EN supabase/functions/reports-generator/index.ts
# Esta funcionalidad se migró a Edge Functions para mejor rendimiento y cacheo de reportes
# Usar los nuevos endpoints /api/reports que son interceptados por el Gateway
# Fecha de deprecación: 6 Feb 2026
# Eliminar después de: 6 Mar 2026

from fastapi import APIRouter
import warnings

router = APIRouter(prefix="/api/reports", tags=["Reports (DEPRECATED)"])

@router.on_event("startup")
async def deprecation_warning():
    warnings.warn(
        "Reports router is deprecated. Use /api/reports (Gateway) instead. "
        "This router will be removed on 6 Mar 2026.",
        DeprecationWarning,
        stacklevel=2
    )

# Rest of existing reports router code...
```

### **Step 3: Update Gateway Routing for Billing (30 minutes)**

```python
# backend/app/core/middleware/gateway.py - Update routing logic
class GatewayRouter:
    def __init__(self):
        self.settings = get_settings()
        self.edge_functions_map = self._build_edge_functions_map()
        # ... existing code ...
    
    def _build_edge_functions_map(self) -> Dict[str, str]:
        """Map endpoint patterns to Edge Function names"""
        return {
            # Business operations
            "/api/business/ingredients": "business-operations",
            "/api/business/products": "business-operations", 
            "/api/business/tables": "business-operations",
            "/api/business/orders": "business-operations",
            
            # Billing operations (NUEVA)
            "/api/billing/emit": "billing-operations",
            "/api/billing/resolutions": "billing-operations",
            "/api/billing/resolutions/sync": "billing-operations",
            "/api/billing/invoices": "billing-operations",
            
            # Tenant management
            "/api/tenants": "tenant-management",
            "/api/super-admin/stores": "tenant-management",
            
            # Reports (future)
            "/api/reports/*": "reports-generator",
        }
    
    def _build_route_table(self) -> Dict[str, RequestSource]:
        """Build routing decision table"""
        return {
            # Edge Function routes (preferred)
            "/api/business/*": RequestSource.EDGE_FUNCTION,
            "/api/billing/*": RequestSource.EDGE_FUNCTION,  # NUEVO
            "/api/tenants/*": RequestSource.EDGE_FUNCTION,
            "/api/super-admin/stores": RequestSource.EDGE_FUNCTION,
            
            # Direct DB routes (legacy/specific) - DEPRECATED
            "/api/inventory/*": RequestSource.DIRECT_DB,  # DEPRECATED - use /api/business/ingredients
            "/api/products/*": RequestSource.DIRECT_DB,   # DEPRECATED - use /api/business/products
            "/api/orders/*": RequestSource.DIRECT_DB,     # DEPRECATED - use /api/business/orders
            "/api/tables/*": RequestSource.DIRECT_DB,     # DEPRECATED - use /api/business/tables
            "/api/cashier/*": RequestSource.DIRECT_DB,    # DEPRECATED - use /api/business/orders + /api/billing/emit
            "/api/reports/*": RequestSource.DIRECT_DB,    # DEPRECATED - use /api/reports (gateway)
        }
```

### **Step 4: Update Main App Integration (30 minutes)**

```python
# backend/main.py - Include billing router
from fastapi import FastAPI
from backend.app.routers import billing

app = FastAPI(title="SETOI Gateway API", version="2.1.0", description="Auth-first architecture with billing integration")

# Include new billing router
app.include_router(billing.router)

# Include legacy routers (still functional but deprecated)
# These will show deprecation warnings
from backend.app.routers.protected import (
    inventory, products, orders, tables, cashier, reports
)

app.include_router(inventory.router, tags=["DEPRECATED"])
app.include_router(products.router, tags=["DEPRECATED"])  
app.include_router(orders.router, tags=["DEPRECATED"])
app.include_router(tables.router, tags=["DEPRECATED"])
app.include_router(cashier.router, tags=["DEPRECATED"])
app.include_router(reports.router, tags=["DEPRECATED"])

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy", 
        "version": "2.1.0", 
        "features": {
            "gateway": settings.ENABLE_GATEWAY,
            "billing_integration": True,  # NEW
            "legacy_routers_deprecated": True,  # NEW
        }
    }

@app.get("/api/deprecation-status")
async def deprecation_status():
    """Show status of deprecated routers"""
    return {
        "deprecated_routers": [
            {
                "router": "/api/inventory", 
                "deprecated_date": "2026-02-06",
                "removal_date": "2026-03-06",
                "replacement": "/api/business/ingredients"
            },
            {
                "router": "/api/products",
                "deprecated_date": "2026-02-06", 
                "removal_date": "2026-03-06",
                "replacement": "/api/business/products"
            },
            {
                "router": "/api/orders",
                "deprecated_date": "2026-02-06",
                "removal_date": "2026-03-06", 
                "replacement": "/api/business/orders"
            },
            {
                "router": "/api/tables",
                "deprecated_date": "2026-02-06",
                "removal_date": "2026-03-06",
                "replacement": "/api/business/tables"
            },
            {
                "router": "/api/cashier",
                "deprecated_date": "2026-02-06",
                "removal_date": "2026-03-06",
                "replacement": "/api/business/orders + /api/billing/emit"
            },
            {
                "router": "/api/reports",
                "deprecated_date": "2026-02-06",
                "removal_date": "2026-03-06", 
                "replacement": "/api/reports (Gateway)"
            }
        ],
        "new_features": [
            {
                "feature": "billing_integration",
                "endpoints": ["/api/billing/emit", "/api/billing/resolutions", "/api/billing/invoices"],
                "edge_function": "billing-operations"
            }
        ]
    }
```

---

## 🧪 **TESTING REQUIREMENTS**

### **Integration Tests**
```python
# backend/tests/billing/test_billing_router_integration.py
class TestBillingRouterIntegration:
    async def test_billing_router_gateway_interception(self):
        """Test billing endpoints intercepted by gateway"""
        
    async def test_auth_context_propagation(self):
        """Test auth context passed to Edge Functions correctly"""
        
    async def test_deprecated_router_warnings(self):
        """Test deprecated routers show warnings"""
        
    async def test_billing_permissions_enforcement(self):
        """Test billing endpoints enforce correct permissions"""
```

---

## 🧾 **LEGACY ROUTER DEPRECATION SUMMARY**

| Router | Status | Replacement | Removal Date |
|--------|--------|------------|--------------|
| `/api/inventory` | DEPRECATED | `/api/business/ingredients` | 6 Mar 2026 |
| `/api/products` | DEPRECATED | `/api/business/products` | 6 Mar 2026 |
| `/api/orders` | DEPRECATED | `/api/business/orders` | 6 Mar 2026 |
| `/api/tables` | DEPRECATED | `/api/business/tables` | 6 Mar 2026 |
| `/api/cashier` | DEPRECATED | `/api/business/orders` + `/api/billing/emit` | 6 Mar 2026 |
| `/api/reports` | DEPRECATED | `/api/reports` (Gateway) | 6 Mar 2026 |

### **Migration Path for Frontend**
- **Inventory** → Change `/api/inventory/ingredients` to `/api/business/ingredients`
- **Products** → Change `/api/products` to `/api/business/products`  
- **Orders** → Change `/api/orders` to `/api/business/orders`
- **Tables** → Change `/api/tables` to `/api/business/tables`
- **Cashier** → Split functionality: orders to `/api/business/orders`, billing to `/api/billing/emit`
- **Reports** → Change `/api/reports` to new gateway-routed `/api/reports`

---

## ✅ **DEFINITION OF DONE**

### **Billing Integration Complete**
- [ ] Billing router functional and integrated
- [ ] Gateway routing configured for billing
- [ ] Auth permissions enforced correctly
- [ ] Edge Function integration working

### **Legacy Deprecation Complete**
- [ ] All legacy routers marked with deprecation comments
- [ ] Deprecation warnings implemented
- [ ] Migration path documented clearly
- [ ] Backward compatibility maintained

### **System Ready**
- [ ] Billing + business operations working end-to-end
- [ ] Clear path for frontend migration
- [ ] Ready for Phase 6 (Testing)

---

**Status**: Ready for Implementation  
**Risk**: Low (Router configuration)