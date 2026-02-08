"""Protected routers: Inventory (Supplies).

Endpoints for supplies under `/api/v1/inventory`.
Uses Edge Function `ingredient_management` via EdgeFunctionHelper.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.schemas.protected.inventory import (
    InsumoCreate,
    InsumoUpdate,
)
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(tags=["inventory"])


@router.get("/")
async def inventory_root():
    return {"ok": True}


@router.get("/supplies/")
async def list_supplies(request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "ingredient_management",
        {"action": "list", "tenant_id": tenant_id},
    )
    return result.get("data", [])


@router.post("/supplies/")
async def create_supply(i: InsumoCreate, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "ingredient_management",
        {
            "action": "create",
            "tenant_id": tenant_id,
            "nombre": i.nombre,
            "unidad_medida": i.unidad_medida,
            "costo": i.costo,
            "stock_actual": i.stock_actual,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error creando insumo")
        )
    return result.get("data")


@router.patch("/supplies/{supply_id}")
async def update_supply(supply_id: int, i: InsumoUpdate, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    payload = {
        "action": "update",
        "tenant_id": tenant_id,
        "insumo_id": supply_id,
    }
    update_data = i.model_dump(exclude_unset=True)
    payload.update(update_data)
    result = await EdgeFunctionHelper.call_edge_function(
        "ingredient_management", payload
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error actualizando insumo")
        )
    return result.get("data")


@router.delete("/supplies/{supply_id}")
async def delete_supply(supply_id: int, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "ingredient_management",
        {"action": "delete", "tenant_id": tenant_id, "insumo_id": supply_id},
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error eliminando insumo")
        )
    return {"ok": True}


@router.post("/supplies/{supply_id}/adjust-stock")
async def adjust_stock(supply_id: int, cantidad: float, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "ingredient_management",
        {
            "action": "adjust_stock",
            "tenant_id": tenant_id,
            "insumo_id": supply_id,
            "cantidad": cantidad,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error ajustando stock")
        )
    return result.get("data")
