"""Schemas para operaciones de tenant users."""

from pydantic import BaseModel, EmailStr
from typing import Optional, Literal
from datetime import datetime


class TenantUserResponse(BaseModel):
    """
    Response de usuario de tenant.

    Atributos:
        user_id: Identificador del usuario
        tenant_id: Identificador del tenant
        email: Email del usuario
        role: Rol del usuario en el tenant
        assigned_at: Fecha de asignación al tenant
        assigned_by: ID del usuario que realizó la asignación
    """

    user_id: str
    tenant_id: str
    email: str
    role: Literal["owner", "admin", "employee"]
    assigned_at: datetime
    assigned_by: Optional[str] = None


class AssignUserRequest(BaseModel):
    """
    Request para asignar usuario a tenant.

    Atributos:
        user_email: Email del usuario
        role: Rol del usuario en el tenant
    """

    user_email: EmailStr
    role: Literal["owner", "admin", "employee"]


class TenantUserCreateRequest(BaseModel):
    """
    Request para crear usuario en tenant.

    Atributos:
        email: Email del usuario
        name: Nombre del usuario
        role: Rol del usuario en el tenant
    """

    email: EmailStr
    name: str
    role: Literal["owner", "admin", "employee"]
