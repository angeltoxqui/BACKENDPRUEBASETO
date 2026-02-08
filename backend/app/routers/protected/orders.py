"""Protected routers: Orders.

Endpoints for orders under `/api/v1/orders`.
Uses Edge Function `order_management` via EdgeFunctionHelper.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.schemas.protected.inventory import AgregarProductoReq
from fastapi import APIRouter, HTTPException, Request, status

router = APIRouter(tags=["orders"])


@router.get("/")
async def orders_health():
    """Health check for orders module."""
    return {"ok": True, "module": "orders"}


@router.post("/open/{table_id}")
async def open_order(table_id: int, request: Request):
    """Open a new order on a table."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {"action": "create", "tenant_id": tenant_id, "mesa_id": table_id, "items": []},
    )
    if not result.get("success"):
        detail = result.get("error", "Error opening order")
        code = status.HTTP_400_BAD_REQUEST
        if "no encontrada" in detail.lower() or "not found" in detail.lower():
            code = status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=detail)
    return {"ok": True, "order_id": result.get("orden_id")}


@router.get("/table/{table_id}/active")
async def get_active_order(table_id: int, request: Request):
    """Get the active (unpaid) order for a table."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {"action": "list", "tenant_id": tenant_id},
    )
    orders = result.get("data", [])
    if isinstance(orders, list):
        for orden in orders:
            if orden.get("mesa_id") == table_id and orden.get("estado") != "pagada":
                return {
                    "order_id": orden["id"],
                    "total": orden.get("total", 0),
                    "items": orden.get("items", []),
                }
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="No active order found"
    )


@router.post("/{order_id}/add-item")
async def add_item(order_id: int, r: AgregarProductoReq, request: Request):
    """Add a product to an existing order."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "add_item",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "producto_id": r.producto_id,
            "cantidad": r.cantidad,
            "nota": r.notas,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Error adding item"),
        )
    return {"ok": True}


@router.post("/{order_id}/cancel")
async def cancel_order(order_id: int, request: Request):
    """Cancel an order."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "update_status",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "estado": "cancelada",
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Error cancelling order"),
        )
    return {"ok": True}


@router.get("/{order_id}")
async def get_order(order_id: int, request: Request):
    """Get order by ID."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {"action": "list", "tenant_id": tenant_id},
    )
    orders = result.get("data", [])
    if isinstance(orders, list):
        for orden in orders:
            if orden.get("id") == order_id:
                return {
                    "order_id": orden["id"],
                    "status": orden.get("estado"),
                    "total": orden.get("total", 0),
                    "items": orden.get("items", []),
                }
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")


@router.patch("/{order_id}")
async def update_order_status(
    order_id: int, request: Request, estado: str | None = None
):
    """Update order status."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    if not estado:
        return {"ok": True, "order_id": order_id}
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "update_status",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "estado": estado,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=result.get("error", "Order not found"),
        )
    return {"ok": True, "order_id": order_id}


@router.post("/{order_id}/deliver")
async def deliver_order(order_id: int, request: Request):
    """Mark order as delivered to the table (waiter action)."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "update_status",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "nuevo_estado": "entregada",
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=404, detail=result.get("error", "Order not found")
        )
    return {"ok": True}


@router.post("/{order_id}/request-bill")
async def request_bill(order_id: int, request: Request):
    """Customer requests the bill (waiter action)."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    result = await EdgeFunctionHelper.call_edge_function(
        "order_management",
        {
            "action": "update_status",
            "tenant_id": tenant_id,
            "orden_id": order_id,
            "nuevo_estado": "por_cobrar",
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=404, detail=result.get("error", "Order not found")
        )
    return {"ok": True}
