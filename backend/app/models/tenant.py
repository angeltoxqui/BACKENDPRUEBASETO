"""Modelo Tenant (negocio/tienda) para la DB master.

Cada tenant representa un negocio independiente con su propia base de datos.
La URL de la DB se almacena aquí y se usa para conectarse dinámicamente.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean
from sqlalchemy import DateTime
from sqlalchemy import func
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from .base import Base


class Tenant(Base):
    """Negocio/tienda con su propia base de datos."""

    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Identificador único del tenant (slug URL-friendly)
    slug: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )

    # Nombre visible del negocio
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)

    # URL de conexión a la DB del tenant
    # Ej: "sqlite:///./tenants/tenant_1.db" o "postgresql://user:pass@host/db"
    db_url: Mapped[str] = mapped_column(Text, nullable=False)

    # Estado del tenant
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Plan/suscripción (para futuro billing)
    plan: Mapped[str] = mapped_column(String(50), default="free")

    # Contacto del negocio
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telefono: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, onupdate=func.now(), nullable=True
    )

    def __repr__(self) -> str:
        return f"<Tenant(id={self.id}, slug={self.slug}, nombre={self.nombre})>"
