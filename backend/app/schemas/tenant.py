"""Schemas Pydantic para Tenant (negocio/tienda)."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from pydantic import EmailStr
from pydantic import Field


class TenantCreate(BaseModel):
    """Request para crear un nuevo tenant."""

    slug: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-z0-9_-]+$",
        description="Identificador único URL-friendly (solo minúsculas, números, guiones)",
    )
    nombre: str = Field(..., min_length=2, max_length=200)
    db_url: str | None = Field(
        None,
        description="URL de la DB. Si no se provee, se genera automáticamente (SQLite)",
    )
    plan: str = Field(default="free", max_length=50)
    email: EmailStr | None = None
    telefono: str | None = Field(None, max_length=50)


class TenantUpdate(BaseModel):
    """Request para actualizar un tenant."""

    nombre: str | None = Field(None, min_length=2, max_length=200)
    db_url: str | None = None
    is_active: bool | None = None
    plan: str | None = Field(None, max_length=50)
    email: EmailStr | None = None
    telefono: str | None = Field(None, max_length=50)


class TenantResp(BaseModel):
    """Response público de tenant."""

    id: int
    slug: str
    nombre: str
    db_url: str
    is_active: bool
    plan: str
    email: str | None = None
    telefono: str | None = None
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class TenantListResp(BaseModel):
    """Response para listar tenants (sin db_url por seguridad)."""

    id: int
    slug: str
    nombre: str
    is_active: bool
    plan: str
    created_at: datetime

    model_config = {"from_attributes": True}
