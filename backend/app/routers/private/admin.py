"""Private routers: Admin (tenant user management).

Endpoints under `/api/v1/admin/users`.
Uses RPCs `get_tenant_user_accounts`, `create_tenant_user_account`,
`update_tenant_user_status`.
"""

from backend.app.core.client.edge_function_helper import EdgeFunctionHelper
from backend.app.schemas.users import UsuarioCreate, UsuarioResp
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/")
async def admin_health():
    """Health check for admin module."""
    return {"ok": True, "module": "admin"}


@router.post("/users/", response_model=UsuarioResp)
async def create_user(user: UsuarioCreate, request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_rpc_function(
        "create_tenant_user_account",
        {
            "p_tenant_id": tenant_id,
            "p_username": user.username,
            "p_password": user.password,
            "p_rol": user.rol,
        },
    )
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/users/", response_model=list[UsuarioResp])
async def list_users(request: Request):
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant no resuelto")
    result = await EdgeFunctionHelper.call_rpc_function(
        "get_tenant_user_accounts",
        {"p_tenant_id": tenant_id},
    )
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result if isinstance(result, list) else []


@router.patch("/users/{user_id}/status")
async def update_user_status(user_id: int, status_update: dict, request: Request):
    """Update user status (active/suspended)."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="Tenant not resolved")
    new_status = status_update.get("status", "suspended")
    result = await EdgeFunctionHelper.call_rpc_function(
        "update_tenant_user_status",
        {"p_tenant_id": tenant_id, "p_user_id": user_id, "p_status": new_status},
    )
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    return {"ok": True, "user_id": user_id, "status": new_status}
