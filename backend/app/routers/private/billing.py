"""Private routers: Billing (payments and order summary).

Endpoints under `/api/v1/billing`.
Uses Edge Function `order_management` (pay, list actions) via EdgeFunctionHelper.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.schemas.protected.pay import PagoReq
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/billing")


@router.get("/")
async def billing_health():
    """Health check for billing module."""
    return {"ok": True, "module": "billing"}


@router.post("/orders/{order_id}/pay")
async def pay_order(order_id: int, data: PagoReq, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "pay",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "propina": data.propina,
            "tipo_pago": data.metodo_pago,
            "es_factura_electronica": data.factura_electronica,
            "cliente_doc": data.cliente_doc,
            "cliente_nombre": data.cliente_nombre,
            "cliente_email": data.cliente_email,
            "cliente_tel": data.cliente_tel,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error pagando orden")
        )
    return {"ok": True}


@router.get("/{order_id}")
async def billing_summary(order_id: int, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {"action": "list", "tenant_id": tenant_id, "estado": "pagada"},
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error obteniendo resumen")
        )
    orders = result.get("data", [])
    # Buscar la orden específica
    order = next((o for o in orders if o.get("id") == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    return order
