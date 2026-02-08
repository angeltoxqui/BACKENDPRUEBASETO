"""
Super Admin router - Gestión de tenants y administradores via Edge Functions.

Este router maneja operaciones de super administrador:
- Listar/crear/modificar tenants (tiendas)
- Gestión de superadministradores
- Provisioning de nuevas tiendas

Todos los endpoints usan Edge Functions en lugar de acceso directo a DB.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from backend.app.core.security import get_current_superadmin
from backend.app.core.security.auth_context import (
    ensure_superadmin_context,
    PayloadBuilder,
)
from backend.app.core.client.edge_function_helper import (
    call_edge_function,
    call_rpc_function,
)
from backend.app.schemas.public.superadmin import (
    CreateStoreRequest,
    StoreResponse,
    SuperAdminResponse,
    CreateSuperAdminRequest,
)
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/super-admin", tags=["superadmin"])


@router.get("/")
async def superadmin_health():
    """Health check for superadmin module."""
    return {"ok": True, "module": "super-admin"}


@router.get("/stores/", response_model=List[StoreResponse])
async def list_stores(
    request: Request, current_user: dict = Depends(get_current_superadmin)
):
    """
    Lista todas las tiendas/tenants del sistema.
    Proxy a Edge Function 'tenant_management'.
    """
    # Validar contexto de superadmin (sin tenant)
    ensure_superadmin_context(current_user, request)

    # Construir payload sin tenant context
    payload = PayloadBuilder.build_superadmin_payload(
        action="list", user_id=current_user.get("user_id")
    )

    status_code, data = await call_edge_function("tenant_management", payload)

    if status_code != 200:
        raise HTTPException(
            status_code=status_code, detail=data.get("error", "Error listing stores")
        )

    return data.get("data", [])


@router.post(
    "/stores/", response_model=StoreResponse, status_code=status.HTTP_201_CREATED
)
async def create_store(
    store_data: CreateStoreRequest,
    request: Request,
    current_user: dict = Depends(get_current_superadmin),
):
    """
    Crea una nueva tienda/tenant y provisiona schema.
    Llama al RPC 'create_store_tenant' directamente.
    """
    # Validar contexto de superadmin (sin tenant)
    ensure_superadmin_context(current_user, request)

    try:
        # Llamar al RPC de provisioning
        rpc_params = {
            "tenant_id": store_data.tenant_id,
            "name": store_data.name,
            "plan": store_data.plan,
            "owner_email": store_data.owner_email,
            "admin_name": store_data.admin_name,
            "actor_user_id": current_user.get("user_id"),
        }

        status_code, result = await call_rpc_function("create_store_tenant", rpc_params)

        if status_code != 200:
            raise HTTPException(
                status_code=status_code,
                detail=result.get("error", "Error creating store"),
            )

        # Log successful store creation
        logger.info(
            f"Store created: {store_data.tenant_id} by superadmin {current_user.get('user_id')}"
        )

        return {
            "tenant_id": store_data.tenant_id,
            "schema_name": f"tenant_{store_data.tenant_id.replace('tenant_', '')}",
            "name": store_data.name,
            "plan": store_data.plan,
            "status": "active",
            "created_by": current_user.get("user_id"),
        }

    except Exception as e:
        logger.error(f"Error creating store {store_data.tenant_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal error creating store",
        )


@router.patch("/stores/{tenant_id}/status")
async def update_store_status(
    tenant_id: str,
    status_update: dict,
    current_user: dict = Depends(get_current_superadmin),
):
    """
    Actualiza el status de una tienda (active/suspended).
    Proxy a Edge Function 'tenant_management'.
    """
    payload = {
        "action": "update_status",
        "tenant_id": tenant_id,
        "status": status_update.get("status"),
        "user_id": current_user.get("user_id"),
    }

    status_code, data = await call_edge_function("tenant_management", payload)

    if status_code != 200:
        raise HTTPException(
            status_code=status_code,
            detail=data.get("error", "Error updating store status"),
        )

    return data


@router.get("/superadmins/", response_model=List[SuperAdminResponse])
async def list_superadmins(current_user: dict = Depends(get_current_superadmin)):
    """
    Lista todos los superadministradores.
    Proxy a Edge Function 'superadmin_management'.
    """
    payload = {"action": "list", "user_id": current_user.get("user_id")}

    status_code, data = await call_edge_function("superadmin_management", payload)

    if status_code != 200:
        raise HTTPException(
            status_code=status_code,
            detail=data.get("error", "Error listing superadmins"),
        )

    return data.get("data", [])


@router.post("/superadmins/", response_model=SuperAdminResponse)
async def create_superadmin(
    superadmin_data: CreateSuperAdminRequest,
    current_user: dict = Depends(get_current_superadmin),
):
    """
    Añade un nuevo superadministrador.
    Proxy a Edge Function 'superadmin_management'.
    """
    payload = {
        "action": "create",
        "email": superadmin_data.email,
        "created_by": current_user.get("user_id"),
    }

    status_code, data = await call_edge_function("superadmin_management", payload)

    if status_code != 200:
        raise HTTPException(
            status_code=status_code,
            detail=data.get("error", "Error creating superadmin"),
        )

    return data
