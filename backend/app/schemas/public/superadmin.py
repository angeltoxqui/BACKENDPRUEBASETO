"""Schemas para operaciones de super administrador."""

from pydantic import BaseModel, EmailStr
from typing import Optional, Literal
from datetime import datetime


class CreateStoreRequest(BaseModel):
    """
    Request para crear una nueva tienda/tenant.

    Atributos:
        tenant_id: Identificador opcional (numérico). Si no se provee, el sistema auto-asigna uno.
        name: Nombre de la tienda
        plan: Plan de suscripción
        owner_email: Email del propietario
        admin_name: Nombre del administrador inicial
    """

    tenant_id: Optional[str] = None
    name: str
    plan: Literal["basic", "premium", "enterprise"] = "basic"
    owner_email: EmailStr
    admin_name: str


class StoreResponse(BaseModel):
    """
    Response de información de tienda/tenant.

    Atributos:
        tenant_id: Identificador único del tenant
        schema_name: Nombre del schema en la base de datos
        name: Nombre de la tienda
        plan: Plan de suscripción
        status: Estado del tenant
        created_at: Fecha de creación
        created_by: ID del superadmin que creó el tenant
        admin_name: Nombre del administrador inicial
        admin_email: Email del administrador inicial
    """

    tenant_id: str
    schema_name: str
    name: str
    plan: str
    status: Literal["active", "suspended", "inactive"]
    created_at: Optional[datetime] = None
    created_by: Optional[str] = None
    admin_name: Optional[str] = None
    admin_email: Optional[str] = None


class CreateSuperAdminRequest(BaseModel):
    """
    Request para crear un nuevo superadministrador.

    Atributos:
        email: Email del superadmin
    """

    email: EmailStr


class SuperAdminResponse(BaseModel):
    """
    Response de información de superadministrador.

    Atributos:
        id: Identificador del superusario
        email: Email del superadmin
        created_at: Fecha de creacion
        created_by: ID del superadmin que creo el superadmin
    """

    id: str
    email: str
    created_at: datetime
    created_by: Optional[str] = None
