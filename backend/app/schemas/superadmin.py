"""Schemas Pydantic para SuperAdmin y autenticación."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from pydantic import EmailStr
from pydantic import Field


# --- Auth ---
class SuperAdminLoginReq(BaseModel):
    """Request para login de superadmin."""

    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=4)


class SuperAdminLoginResp(BaseModel):
    """Response de login exitoso."""

    access_token: str
    token_type: str = "bearer"
    username: str
    is_superadmin: bool = True


# --- CRUD ---
class SuperAdminCreate(BaseModel):
    """Crear un nuevo superadmin (solo desde código/seed)."""

    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8)
    email: EmailStr | None = None


class SuperAdminResp(BaseModel):
    """Response público de superadmin (sin password)."""

    id: int
    username: str
    email: str | None = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
