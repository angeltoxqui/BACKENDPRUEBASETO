"""Private routers: Reports.

Endpoints under `/api/v1/reports`.
Uses RPCs `get_tenant_report_today`, `get_tenant_dashboard`,
`get_tenant_stock_report`, `get_tenant_movements` via EdgeFunctionHelper.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/reports")


@router.get("/")
async def reports_health():
    """Health check for reports module."""
    return {"ok": True, "module": "reports"}


@router.get("/today")
async def report_today(request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_rpc_function(
        "get_tenant_report_today",
        {"p_tenant_id": tenant_id},
    )
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/dashboard")
async def dashboard(request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_rpc_function(
        "get_tenant_dashboard",
        {"p_tenant_id": tenant_id},
    )
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/stock")
async def report_stock(request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_rpc_function(
        "get_tenant_stock_report",
        {"p_tenant_id": tenant_id},
    )
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result if isinstance(result, list) else []


@router.get("/movements")
async def report_movements(request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_rpc_function(
        "get_tenant_movements",
        {"p_tenant_id": tenant_id, "p_limit": 50},
    )
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result if isinstance(result, list) else []
