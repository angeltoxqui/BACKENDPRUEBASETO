from datetime import datetime
from decimal import Decimal
from typing import List
from typing import Optional
from typing import TYPE_CHECKING

from app.models.base import Base  # referencia a la base declarativa del proyecto
from sqlalchemy import Boolean
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import func
from sqlalchemy import Integer
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

if TYPE_CHECKING:
    from app.models.users import Cliente

    from backend.app.models.inventory import Producto


class Mesa(Base):
    __tablename__ = "mesas"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    nombre: Mapped[str] = mapped_column(String(30))
    ocupada: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    ordenes: Mapped[list["Orden"]] = relationship("Orden", back_populates="mesa")
    notas: Mapped[str | None] = mapped_column(String(100), nullable=True)


class Orden(Base):
    __tablename__ = "ordenes"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    mesa_id: Mapped[int] = mapped_column(ForeignKey("mesas.id"))
    cliente_id: Mapped[int | None] = mapped_column(
        ForeignKey("clientes.id"), nullable=True
    )
    estado: Mapped[str] = mapped_column(String(30), default="abierta")
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    total: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=Decimal("0"))
    propina: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=Decimal("0"))
    tipo_pago: Mapped[str | None] = mapped_column(String(30), nullable=True)
    es_factura_electronica: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    mesa: Mapped["Mesa"] = relationship("Mesa", back_populates="ordenes")
    cliente: Mapped[Optional["Cliente"]] = relationship("Cliente")
    items: Mapped[list["DetalleOrden"]] = relationship(
        "DetalleOrden", back_populates="orden", cascade="all, delete-orphan"
    )


class DetalleOrden(Base):
    __tablename__ = "detalle_orden"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    orden_id: Mapped[int] = mapped_column(ForeignKey("ordenes.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    cantidad: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    notas: Mapped[str] = mapped_column(String(30), nullable=True)
    orden: Mapped["Orden"] = relationship("Orden", back_populates="items")
    producto: Mapped["Producto"] = relationship("Producto", back_populates="items")
