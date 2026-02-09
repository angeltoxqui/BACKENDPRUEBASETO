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
        # Determinar si el tenant_id solicitado es numérico; si no, dejar que Supabase lo auto-asigne
        numeric_tenant_id = None
        if store_data.tenant_id:
            try:
                numeric_tenant_id = int(store_data.tenant_id)
            except (TypeError, ValueError):
                logger.warning(
                    "Ignoring non-numeric tenant_id '%s'; Supabase will auto-assign",
                    store_data.tenant_id,
                )

        # Llamar al RPC de provisioning
        rpc_params = {
            "p_name": store_data.name,
            "p_owner_email": store_data.owner_email,
            "p_owner_name": store_data.admin_name,
            "p_plan": store_data.plan,
            "p_tenant_id": numeric_tenant_id,
            "p_owner_user_id": None,
        }

        status_code, result = await call_rpc_function("create_store_tenant", rpc_params)

        if status_code != 200:
            raise HTTPException(
                status_code=status_code,
                detail=result.get("error", "Error creating store"),
            )

        # Usar la respuesta del RPC para exponer la metadata real del tenant
        store_payload = result if isinstance(result, dict) else {}
        tenant_id = store_payload.get("tenant_id") or numeric_tenant_id
        schema_name = store_payload.get("schema_name")
        if not schema_name and tenant_id is not None:
            schema_name = f"tenant_{str(tenant_id).zfill(6)}"

        logger.info(
            "Store created: %s by superadmin %s",
            tenant_id or store_data.tenant_id,
            current_user.get("user_id"),
        )

        return {
            "tenant_id": str(tenant_id)
            if tenant_id is not None
            else store_data.tenant_id,
            "schema_name": schema_name,
            "name": store_payload.get("name", store_data.name),
            "plan": store_payload.get("plan", store_data.plan),
            "status": store_payload.get("status", "active"),
            "created_at": store_payload.get("created_at"),
            "created_by": current_user.get("user_id"),
            "admin_name": store_data.admin_name,
            "admin_email": store_data.owner_email,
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
