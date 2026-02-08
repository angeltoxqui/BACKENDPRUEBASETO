"""Routers protegidos: Products.

Endpoints de productos bajo `/api/v1/products`.
Usa Edge Function `product_management` via EdgeFunctionHelper.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.schemas.protected.products import ProductoCreate, ProductoUpdate
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(tags=["products"])


@router.get("/")
async def list_products(request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "product_management",
        {"action": "list", "tenant_id": tenant_id},
    )
    return result.get("data", [])


@router.post("/")
async def create_product(p: ProductoCreate, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    receta = [
        {"insumo_id": ing.insumo_id, "cantidad": ing.cantidad_requerida}
        for ing in p.ingredientes
    ]
    result = await EdgeFunctionHelper.call_edge_function(
        "product_management",
        {
            "action": "create",
            "tenant_id": tenant_id,
            "nombre": p.nombre,
            "precio": p.precio,
            "nota": p.notas,
            "receta": receta,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error creando producto")
        )
    return result.get("data")


@router.get("/{product_id}")
async def get_product(product_id: int, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    # List all and filter - simpler than a dedicated RPC for single product
    result = await EdgeFunctionHelper.call_edge_function(
        "product_management",
        {"action": "list", "tenant_id": tenant_id},
    )
    products = result.get("data", [])
    if isinstance(products, list):
        for prod in products:
            if prod.get("id") == product_id:
                return prod
    raise HTTPException(status_code=404, detail="Producto no encontrado")


@router.put("/{product_id}")
async def update_product(product_id: int, p: ProductoUpdate, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    payload: dict = {
        "action": "update",
        "tenant_id": tenant_id,
        "producto_id": product_id,
    }
    update_data = p.model_dump(exclude_unset=True)
    # Map 'notas' field to 'nota' for RPC compatibility
    if "notas" in update_data:
        update_data["nota"] = update_data.pop("notas")
    if "ingredientes" in update_data:
        update_data.pop("ingredientes")  # Handled separately if needed
    payload.update(update_data)
    result = await EdgeFunctionHelper.call_edge_function("product_management", payload)
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error actualizando producto")
        )
    return result.get("data")


@router.delete("/{product_id}")
async def delete_product(product_id: int, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "product_management",
        {"action": "delete", "tenant_id": tenant_id, "producto_id": product_id},
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error eliminando producto")
        )
    return {"ok": True}
