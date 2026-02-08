"""Protected routers: Kitchen.

Endpoints for kitchen under `/api/v1/kitchen`.
Uses RPC `get_tenant_kitchen_orders` and Edge Function `order_management`
via EdgeFunctionHelper.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from fastapi import APIRouter, HTTPException, Request

router = APIRouter()


@router.get("/")
async def kitchen_health():
    """Health check for kitchen module."""
    return {"ok": True, "module": "kitchen"}


@router.get("/pending")
async def get_pending_orders(request: Request):
    """Get all pending orders for the kitchen."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_rpc_function(
        "get_tenant_kitchen_orders",
        {"p_tenant_id": tenant_id},
    )
    return result if result else []


@router.post("/{order_id}/mark-ready")
async def mark_order_ready(order_id: int, request: Request):
    """Kitchen marks an order as ready for delivery."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "update_status",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "nuevo_estado": "listo_para_entregar",
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=404, detail=result.get("error", "Order not found")
        )
    return {"ok": True}


@router.post("/{order_id}/complete")
async def complete_order(order_id: int, request: Request):
    """Kitchen marks an order as fully completed."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "update_status",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "nuevo_estado": "completada",
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=404, detail=result.get("error", "Order not found")
        )
    return {"ok": True}
