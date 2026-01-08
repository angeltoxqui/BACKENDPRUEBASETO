"""Modelos de inventario y recetas (SQLAlchemy 2.0 style)."""
from decimal import Decimal
from typing import List
from typing import Optional
from typing import TYPE_CHECKING

from app.models.base import Base
from sqlalchemy import ForeignKey
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

if TYPE_CHECKING:  # evita ciclos en tiempo de import
    from app.models.tables import DetalleOrden


class Insumo(Base):
    """
    Modelo: Insumo

    Describe un insumo (materia prima) disponible en inventario.

    Columnas:
    - id: PK entero autoincremental. Identificador único del insumo.
        Cumple la función de clave primaria para referencias desde otras
        tablas.

    - nombre: nombre legible del insumo. `unique=True` evita duplicados
        y `index=True` acelera búsquedas por nombre (útil en búsquedas UI).

    - unidad_medida: unidad de medida (kg, l, unidad). Importante para
        interpretar `stock_actual` y calcular conversiones.

    - stock_actual: cantidad disponible. Usamos `Numeric` + `Decimal` para
        evitar errores de punto flotante y mantener precisión.

    - nota: campo opcional con observaciones (proveedor, calidad, etc.).
    """

    __tablename__ = "insumos"

    # PK: identifica el insumo en la BD
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Nombre único y buscable del insumo
    nombre: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )

    # Unidad de medida (p.ej. 'kg', 'l', 'pieza')
    unidad_medida: Mapped[str] = mapped_column(String(20), nullable=False)

    # Costo unitario y stock actual
    costo: Mapped[Decimal] = mapped_column(
        Numeric(10, 3), default=Decimal("0"), nullable=False
    )
    stock_actual: Mapped[Decimal] = mapped_column(
        Numeric(10, 3), default=Decimal("0"), nullable=False
    )

    # Notas opcionales sobre el insumo
    nota: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Relación hacia recetas que usan este insumo
    receta_items: Mapped[list["RecetaInsumo"]] = relationship(
        "RecetaInsumo", back_populates="insumo", cascade="all, delete-orphan"
    )


class Receta(Base):
    """
    Modelo: Receta

    Representa la receta asociada a un `Producto`. Contiene la lista de
    `RecetaInsumo` (items) que indican qué insumos y cantidades se usan.

    Columnas:
    - id: PK de la receta.
    - producto_id: FK a `productos.id` que liga la receta al producto.
    - nota: observaciones sobre la receta.

    Relaciones:
    - items: colección de `RecetaInsumo` (tabla asociativa con cantidad).
      `cascade="all, delete-orphan"` asegura que al eliminar la receta
      se borren sus items asociados.
    """

    __tablename__ = "recetas"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # FK hacia producto; si quieres una receta única por producto, mantener unique=True
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))

    producto: Mapped["Producto"] = relationship(
        "Producto", back_populates="recetes", uselist=False
    )

    # Colección de items (RecetaInsumo) que describen la receta
    items: Mapped[list["RecetaInsumo"]] = relationship(
        "RecetaInsumo",
        back_populates="receta",
        cascade="all, delete-orphan",
    )

    nota: Mapped[str | None] = mapped_column(String(100), nullable=True)


class RecetaInsumo(Base):
    """
    Modelo: RecetaInsumo (tabla asociativa)

    Cada fila indica que una `Receta` usa un `Insumo` en cierta `cantidad`.

    Columnas:
    - id: PK del registro asociativo.
    - receta_id: FK a `recetas.id`.
    - insumo_id: FK a `insumos.id`.
    - cantidad: cantidad requerida del insumo (Decimal/ Numeric).
    - nota: observación particular para este insumo en la receta.

    Relaciones:
    - receta: relación many->one hacia `Receta`.
    - insumo: relación many->one hacia `Insumo`.
    """

    __tablename__ = "receta_insumo"
    id: Mapped[int] = mapped_column(primary_key=True, index=True, unique=True)
    receta_id: Mapped[int] = mapped_column(ForeignKey("recetas.id"), nullable=False)
    insumo_id: Mapped[int] = mapped_column(ForeignKey("insumos.id"), nullable=False)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)

    # Navegación hacia la receta e insumo correspondientes
    receta: Mapped["Receta"] = relationship("Receta", back_populates="items")
    insumo: Mapped["Insumo"] = relationship("Insumo", back_populates="receta_items")

    nota: Mapped[str | None] = mapped_column(String(100), nullable=True)


class Producto(Base):
    """
    Modelo: Producto

    Representa un producto vendible en el POS.

    Columnas:
    - id: PK del producto.
    - nombre: nombre del producto (único y buscable).
    - precio: precio de venta, almacenado como Decimal (Numeric).
    - nota: observaciones del producto.

    Relaciones:
    - receta: relación 1:1 hacia `Receta` (si se modela una receta
    por producto).
    """

    __tablename__ = "productos"
    id: Mapped[int] = mapped_column(primary_key=True, index=True, unique=True)
    nombre: Mapped[str] = mapped_column(String(30), nullable=False)
    precio: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    nota: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Nota: el atributo actual en el código es 'recetea' (posible typo).
    # Mantengo el nombre existente para evitar romper imports, pero
    # se recomienda renombrarlo a 'receta' en un refactor posterior.
    recetes: Mapped[Optional["Receta"]] = relationship(
        "Receta",
        back_populates="producto",
        uselist=False,
    )
    items: Mapped[list["DetalleOrden"]] = relationship(
        "DetalleOrden", back_populates="producto"
    )
