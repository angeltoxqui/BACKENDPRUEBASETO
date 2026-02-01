"""Modelo SuperAdmin para la DB master.

Los superadmins son usuarios globales que pueden:
- Crear/gestionar tenants (negocios)
- Asignar URLs de DB a cada tenant
- Crear admins de tienda
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class SuperAdmin(Base):
    """Usuario superadministrador global (vive en master DB)."""

    __tablename__ = "superadmins"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<SuperAdmin(id={self.id}, user_id={self.user_id})>"
