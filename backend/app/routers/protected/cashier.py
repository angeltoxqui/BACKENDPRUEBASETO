"""Protected routers: Cashier.

Endpoints for cashier under `/api/v1/cashier`.
Uses Edge Function `order_management` (pay action) via EdgeFunctionHelper.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.schemas.protected.pay import PagoReq
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(tags=["cashier"])


@router.get("/")
async def cashier_health():
    """Health check for cashier module."""
    return {"ok": True, "module": "cashier"}


@router.post("/pay/{order_id}")
async def pay_order(order_id: int, data: PagoReq, request: Request):
    """Process payment for an order."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "pay",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "propina": data.propina,
            "tipo_pago": data.metodo_pago,
            "es_factura_electronica": data.factura_electronica,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error processing payment")
        )
    return {"ok": True}
