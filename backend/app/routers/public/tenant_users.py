"""
Tenant Users router - Gestión de usuarios de tenant via Edge Functions.

Este router maneja operaciones de tenant users:
- Listar usuarios de un tenant
- Asignar roles a usuarios
- Gestión de membresías

Todos los endpoints usan Edge Functions en lugar de acceso directo a DB.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request
from backend.app.core.security import get_current_user
from backend.app.core.security.auth_context import ensure_tenant_context, PayloadBuilder
from backend.app.core.client.edge_function_helper import call_edge_function
from backend.app.schemas.public.tenant_users import (
    TenantUserResponse,
    AssignUserRequest,
)

router = APIRouter(prefix="/api/tenant-users", tags=["tenant-users"])


@router.get("/{tenant_id}/users/", response_model=List[TenantUserResponse])
async def list_tenant_users(
    tenant_id: str, request: Request, current_user: dict = Depends(get_current_user)
):
    """
    Lista todos los usuarios de un tenant específico.
    Proxy a Edge Function 'tenant_user_management'.
    """
    # Validar contexto de tenant y que coincida con el path param
    validated_tenant = ensure_tenant_context(current_user, request, tenant_id)

    # Construir payload con tenant context
    payload = PayloadBuilder.build_tenant_payload(
        action="list_users",
        tenant_id=validated_tenant,
        user_id=current_user.get("user_id"),
    )

    status_code, data = await call_edge_function("tenant_user_management", payload)

    if status_code != 200:
        raise HTTPException(
            status_code=status_code,
            detail=data.get("error", "Error listing tenant users"),
        )

    return data.get("data", [])


@router.post("/{tenant_id}/users/", response_model=TenantUserResponse)
async def assign_user_to_tenant(
    tenant_id: str,
    user_data: AssignUserRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Asigna un usuario a un tenant con un rol específico.
    Proxy a Edge Function 'tenant_user_management'.
    """
    payload = {
        "action": "assign_user",
        "tenant_id": tenant_id,
        "user_email": user_data.user_email,
        "role": user_data.role,
        "assigned_by": current_user.get("user_id"),
    }

    status_code, data = await call_edge_function("tenant_user_management", payload)

    if status_code != 200:
        raise HTTPException(
            status_code=status_code,
            detail=data.get("error", "Error assigning user to tenant"),
        )

    return data


@router.delete("/{tenant_id}/users/{user_id}")
async def remove_user_from_tenant(
    tenant_id: str, user_id: str, current_user: dict = Depends(get_current_user)
):
    """
    Remueve un usuario de un tenant.
    Proxy a Edge Function 'tenant_user_management'.
    """
    payload = {
        "action": "remove_user",
        "tenant_id": tenant_id,
        "user_id": user_id,
        "removed_by": current_user.get("user_id"),
    }

    status_code, data = await call_edge_function("tenant_user_management", payload)

    if status_code != 200:
        raise HTTPException(
            status_code=status_code,
            detail=data.get("error", "Error removing user from tenant"),
        )

    return {"message": "User removed successfully"}


@router.patch("/{tenant_id}/users/{user_id}/role")
async def update_user_role(
    tenant_id: str,
    user_id: str,
    role_update: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    Actualiza el rol de un usuario en un tenant.
    Proxy a Edge Function 'tenant_user_management'.
    """
    payload = {
        "action": "update_role",
        "tenant_id": tenant_id,
        "user_id": user_id,
        "new_role": role_update.get("role"),
        "updated_by": current_user.get("user_id"),
    }

    status_code, data = await call_edge_function("tenant_user_management", payload)

    if status_code != 200:
        raise HTTPException(
            status_code=status_code,
            detail=data.get("error", "Error updating user role"),
        )

    return data
