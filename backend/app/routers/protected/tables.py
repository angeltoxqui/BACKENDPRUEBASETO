"""Protected routers: Tables.

Endpoints for tables under `/api/v1/tables`.
Uses Edge Function `table_management` via EdgeFunctionHelper.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.schemas.protected.tables import MesaCreate
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(tags=["tables"])


@router.post("/")
async def create_table(m: MesaCreate, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "table_management",
        {
            "action": "create",
            "tenant_id": tenant_id,
            "nombre": m.nombre,
            "notas": m.notas,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Error creando mesa")
        )
    return result.get("data")


@router.get("/")
async def list_tables(request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "table_management",
        {"action": "list", "tenant_id": tenant_id},
    )
    return result.get("data", [])


@router.patch("/{table_id}/occupy")
async def occupy_table(table_id: int, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "table_management",
        {
            "action": "update_status",
            "tenant_id": tenant_id,
            "mesa_id": table_id,
            "ocupada": True,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Table not found")
        )
    return {"ok": True, "table_id": table_id}


@router.patch("/{table_id}/release")
async def release_table(table_id: int, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_edge_function(
        "table_management",
        {
            "action": "update_status",
            "tenant_id": tenant_id,
            "mesa_id": table_id,
            "ocupada": False,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=400, detail=result.get("error", "Table not found")
        )
    return {"ok": True, "table_id": table_id}
