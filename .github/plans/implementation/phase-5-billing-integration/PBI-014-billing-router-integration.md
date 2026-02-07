# PBI-014: Billing Router Integration

**Epic**: Phase 5 - Billing Integration  
**Priority**: Medium  
**Effort**: 0.5 días  
**Dependencies**: PBI-013  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Integrar routers de billing al sistema de gateway existente, configurar routing hacia billing-operations Edge Function, y marcar routers legacy como deprecados con comentarios indicando migración a Edge Functions.

### **Integration Goals**
1. **Gateway Routing** - Configurar rutas /api/billing/* hacia billing-operations
2. **Auth Integration** - Integrar billing endpoints con auth middleware existente
3. **Legacy Deprecation** - Marcar routers deprecados con comentarios de migración
4. **API Compatibility** - Mantener compatibilidad durante transición

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: Gateway Integration**
- [ ] Billing endpoints route hacia billing-operations Edge Function
- [ ] Auth middleware propaga tenant context correctamente  
- [ ] Response transformation consistent con otros endpoints
- [ ] Error handling unificado

### **AC-2: Router Deprecation**
- [ ] Routers legacy marcados con comentarios de deprecación
- [ ] Comentarios indican destino de migración (Edge Function específica)
- [ ] Documentation actualizada con migration path
- [ ] Dependencies cleanup identificado

### **AC-3: API Consistency**
- [ ] Billing endpoints siguen convenciones de API existentes
- [ ] Response format consistent con business-operations
- [ ] Error codes standardized
- [ ] Swagger documentation actualizada

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: Gateway Routing Configuration (1 hour)**

```python
# File: backend/app/core/gateway.py - Update routing table
class GatewayRouter:
    def _build_edge_functions_map(self) -> Dict[str, str]:
        """Map endpoint patterns to Edge Function names"""
        return {
            # Business operations
            "/api/business/ingredients": "business-operations",
            "/api/business/products": "business-operations", 
            "/api/business/tables": "business-operations",
            "/api/business/orders": "business-operations",
            
            # Billing operations (NEW)
            "/api/billing/invoices": "billing-operations",
            "/api/billing/ranges": "billing-operations",
            "/api/billing/credit-notes": "billing-operations",
            
            # Tenant management
            "/api/tenants": "tenant-management",
            "/api/super-admin/stores": "tenant-management",
            
            # Reports (future)
            "/api/reports/*": "reports-generator",
            
            # Auth flows
            "/api/auth/tenant-login": "tenant-auth-flow"
        }
    
    def _build_route_table(self) -> Dict[str, RequestSource]:
        """Build routing decision table"""
        return {
            # Edge Function routes (preferred)
            "/api/business/*": RequestSource.EDGE_FUNCTION,
            "/api/billing/*": RequestSource.EDGE_FUNCTION,  # NEW
            "/api/tenants/*": RequestSource.EDGE_FUNCTION,
            "/api/super-admin/stores": RequestSource.EDGE_FUNCTION,
            
            # Direct DB routes (legacy/specific)
            "/api/inventory/*": RequestSource.DIRECT_DB,  # Will be deprecated
            "/api/cashier/*": RequestSource.DIRECT_DB,    # Will be deprecated
            
            # Hybrid routes
            "/api/reports/*": RequestSource.HYBRID,
        }
```

### **Step 2: Billing Router Creation (1 hour)**

```python
# File: backend/app/routers/protected/billing.py - NEW
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from typing import Dict, Any, List
from backend.app.core.permissions import (
    require_tenant_access,
    require_permissions,
    require_role
)
from backend.app.core.jwt_claims import JWTClaims, TenantPermissions, TenantRole

router = APIRouter(prefix="/api/billing", tags=["Billing"])

@router.post("/invoices")
@require_permissions(TenantPermissions.ORDERS_COMPLETE, TenantPermissions.ADMIN_BILLING)
async def create_invoice(
    invoice_data: dict,
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Create electronic invoice from order.
    Routes to billing-operations Edge Function.
    """
    # This will be intercepted by Gateway and routed to Edge Function
    pass

@router.get("/invoices")
@require_permissions(TenantPermissions.REPORTS_FINANCIAL)
async def list_invoices(
    current_user: JWTClaims = Depends(require_tenant_access),
    status: str = Query(None, description="Filter by invoice status"),
    limit: int = Query(20, le=100),
    offset: int = Query(0)
):
    """
    List tenant invoices with filtering.
    Routes to billing-operations Edge Function.
    """
    # Gateway will handle routing to Edge Function
    pass

@router.get("/invoices/{invoice_id}")
@require_permissions(TenantPermissions.REPORTS_FINANCIAL)
async def get_invoice(
    invoice_id: int = Path(..., description="Invoice ID"),
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Get specific invoice details.
    Routes to billing-operations Edge Function.
    """
    # Gateway routing
    pass

@router.put("/invoices/{invoice_id}/validate")
@require_permissions(TenantPermissions.ADMIN_BILLING)
async def validate_invoice(
    invoice_id: int = Path(..., description="Invoice ID"),
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Manually validate invoice with DIAN.
    Routes to billing-operations Edge Function.
    """
    # Gateway routing
    pass

@router.post("/ranges/sync")
@require_role(TenantRole.ADMIN)
async def sync_billing_ranges(
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Synchronize billing ranges from Factus.
    Routes to billing-operations Edge Function.
    """
    # Gateway routing
    pass

@router.get("/ranges")
@require_permissions(TenantPermissions.ADMIN_BILLING)
async def list_billing_ranges(
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    List available billing ranges.
    Routes to billing-operations Edge Function.
    """
    # Gateway routing
    pass

@router.put("/ranges/{range_id}/activate")
@require_role(TenantRole.OWNER)
async def activate_billing_range(
    range_id: int = Path(..., description="Billing range ID"),
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Activate specific billing range.
    Routes to billing-operations Edge Function.
    """
    # Gateway routing
    pass

@router.post("/credit-notes")
@require_permissions(TenantPermissions.ADMIN_BILLING)
async def create_credit_note(
    credit_note_data: dict,
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Create credit note for invoice.
    Routes to billing-operations Edge Function.
    """
    # Gateway routing
    pass

# Configuration endpoints
@router.get("/config")
@require_role(TenantRole.ADMIN)
async def get_billing_config(
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Get billing configuration for tenant.
    """
    # This might stay as direct DB access for configuration
    pass

@router.put("/config")
@require_role(TenantRole.OWNER)
async def update_billing_config(
    config_data: dict,
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """
    Update billing configuration (Factus credentials).
    """
    # Direct DB access for sensitive configuration
    pass
```

### **Step 3: Update Main App Router Registration (0.5 hours)**

```python
# File: backend/main.py - Update to include billing router
from backend.app.routers.protected import billing

# Include billing router
app.include_router(billing.router)
```

### **Step 4: Mark Legacy Routers as Deprecated (1 hour)**

```python
# File: backend/app/routers/protected/inventory.py
# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION business-operations EN supabase/functions/business-operations/
# Este router será eliminado en versión futura. Usar /api/business/ingredients en su lugar.
# Migración: inventory operations → business-operations Edge Function
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

from fastapi import APIRouter
# ... resto del código existente

# File: backend/app/routers/protected/products.py  
# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION business-operations EN supabase/functions/business-operations/
# Este router será eliminado en versión futura. Usar /api/business/products en su lugar.
# Migración: products operations → business-operations Edge Function
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

# File: backend/app/routers/protected/tables.py
# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION business-operations EN supabase/functions/business-operations/
# Este router será eliminado en versión futura. Usar /api/business/tables en su lugar.
# Migración: tables operations → business-operations Edge Function
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

# File: backend/app/routers/protected/orders.py
# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION business-operations EN supabase/functions/business-operations/
# Este router será eliminado en versión futura. Usar /api/business/orders en su lugar.
# Migración: orders operations → business-operations Edge Function
# Integración con billing: orders can trigger invoice generation via billing-operations
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

# File: backend/app/routers/protected/cashier.py
# DEPRECADO: FUNCIONALIDAD INTEGRADA EN orders + billing EN supabase/functions/business-operations/ Y billing-operations/
# Este router será eliminado en versión futura. Funcionalidad distribuida en:
# - Order completion: /api/business/orders
# - Invoice generation: /api/billing/invoices
# - Payment processing: integrated with orders workflow
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

# File: backend/app/routers/protected/reports.py
# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION reports-generator EN supabase/functions/reports-generator/
# Este router será eliminado en versión futura. Usar /api/reports/* en su lugar.
# Migración: reports generation → reports-generator Edge Function + billing reports integration
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

# File: backend/app/routers/protected/kitchen.py
# DEPRECADO: FUNCIONALIDAD INTEGRADA EN orders workflow EN supabase/functions/business-operations/
# Este router será eliminado en versión futura. Usar /api/business/orders para kitchen operations.
# Migración: kitchen operations → business-operations Edge Function (orders module)
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026
```

### **Step 5: Update Permissions for Billing (0.5 hours)**

```python
# File: backend/app/core/jwt_claims.py - Add billing permissions
class TenantPermissions(str, Enum):
    # ... existing permissions ...
    
    # Billing permissions (NEW)
    BILLING_READ = "billing:read"
    BILLING_WRITE = "billing:write"
    BILLING_ADMIN = "billing:admin"
    
    # Admin functions (UPDATE)
    ADMIN_USERS = "admin:users"
    ADMIN_SETTINGS = "admin:settings"
    ADMIN_BILLING = "admin:billing"  # NEW

class ClaimsBuilder:
    @staticmethod
    def _default_permissions_for_role(role: TenantRole) -> List[TenantPermissions]:
        """Default permissions by role"""
        base_permissions = [
            TenantPermissions.INVENTORY_READ,
            TenantPermissions.PRODUCTS_READ,
            TenantPermissions.ORDERS_READ
        ]
        
        if role in [TenantRole.EMPLOYEE, TenantRole.ADMIN, TenantRole.OWNER]:
            base_permissions.extend([
                TenantPermissions.ORDERS_WRITE,
                TenantPermissions.ORDERS_COMPLETE
            ])
        
        if role in [TenantRole.ADMIN, TenantRole.OWNER]:
            base_permissions.extend([
                TenantPermissions.INVENTORY_WRITE,
                TenantPermissions.PRODUCTS_WRITE,
                TenantPermissions.REPORTS_SALES,
                TenantPermissions.REPORTS_INVENTORY,
                TenantPermissions.BILLING_READ,  # NEW
                TenantPermissions.BILLING_WRITE  # NEW
            ])
        
        if role == TenantRole.OWNER:
            base_permissions.extend([
                TenantPermissions.INVENTORY_DELETE,
                TenantPermissions.PRODUCTS_DELETE,
                TenantPermissions.REPORTS_FINANCIAL,
                TenantPermissions.ADMIN_USERS,
                TenantPermissions.ADMIN_SETTINGS,
                TenantPermissions.ADMIN_BILLING  # NEW
            ])
        
        return base_permissions
```

---

## 🧪 **TESTING REQUIREMENTS**

### **Integration Tests**
```python
# backend/tests/billing/test_billing_router_integration.py
class TestBillingRouterIntegration:
    async def test_billing_routes_to_edge_function(self):
        """Test billing endpoints route to Edge Function"""
        
    async def test_auth_middleware_integration(self):
        """Test auth context propagated to billing operations"""
        
    async def test_permissions_enforcement(self):
        """Test billing permissions enforced correctly"""
        
    async def test_response_format_consistency(self):
        """Test billing responses consistent with other endpoints"""
```

---

## ✅ **DEFINITION OF DONE**

### **Router Integration Complete**
- [ ] Billing router created and registered
- [ ] Gateway routing configured for billing endpoints
- [ ] Auth middleware integration working
- [ ] Permissions system applied to billing operations

### **Legacy Deprecation Complete**
- [ ] All legacy routers marked with deprecation comments
- [ ] Migration paths documented in comments
- [ ] Deprecation dates specified
- [ ] Documentation updated

### **System Integration Validated**
- [ ] End-to-end billing flow working
- [ ] API consistency maintained
- [ ] Ready for production deployment

---

**Status**: Ready for Implementation  
**Risk**: Low (Configuration changes)