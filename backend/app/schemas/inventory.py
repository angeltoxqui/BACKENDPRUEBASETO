"""
Docstring para backend.app.schemas.inventory
"""
from typing import List
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
"""Schemas de inventario: insumos, ingredientes y productos.

Documentación y campos siguiendo el estilo de `app.models.products`.
Cada schema incluye una sección de "Columnas / Campos" describiendo
su propósito y tipo.
"""


class InsumoBase(BaseModel):
    """Campos básicos que representan un insumo (materia prima).

    Columnas / Campos:
    - `nombre` (str): nombre legible del insumo, usado en interfaces.
    - `unidad_medida` (str): unidad en la que se mide el insumo (kg, l, unidad).
    - `costo` (float): costo unitario del insumo. Se usa `float` por compatibilidad;
      considerar `Decimal` en migración futura.
    - `stock_actual` (float): cantidad disponible en inventario.
    """

    # Nombre legible del insumo
    nombre: str

    # Unidad de medida para interpretar `stock_actual`
    unidad_medida: str

    # Costo unitario (float por compatibilidad actual)
    costo: float

    # Stock disponible en `unidad_medida`
    stock_actual: float


class InsumoCreate(InsumoBase):
    """Schema usado al crear un nuevo insumo en la API."""


class InsumoResp(InsumoBase):
    """Respuesta que incluye el `id` del insumo y puede crearse desde ORM.

    Ejemplo de uso: respuesta de `GET /insumos/{id}`.
    """

    # Identificador del insumo
    id: int
    model_config = ConfigDict(from_attributes=True)


class InsumoUpdate(BaseModel):
    """Campos opcionales para actualizar un insumo.

    Todos los campos son opcionales para permitir actualizaciones parciales.
    """

    nombre: str | None = None
    unidad_medida: str | None = None
    costo: float | None = None
    stock_actual: float | None = None


class IngredienteReceta(BaseModel):
    """Define la cantidad de un `insumo` requerido por una receta/producto.

    Campos:
    - `insumo_id` (int): id del `Insumo` usado
    - `cantidad_requerida` (float): cantidad consumida por unidad de producto
    """

    # ID del insumo referenciado
    insumo_id: int

    # Cantidad requerida del insumo por unidad de producto
    cantidad_requerida: float


class IngredienteCreate(BaseModel):
    """Referencia mínima a un insumo dentro de un payload.

    Campos:
    - `id` (int): identificador del insumo.
    """

    # Identificador del insumo
    id: int
    model_config = ConfigDict(from_attributes=True)


class IngredienteUpdate(BaseModel):
    """Campos opcionales para modificar un ingrediente en una receta."""

    id: int | None = None
    cantidad_requerida: float | None = None


class ProductoCreate(BaseModel):
    """Schema para crear o actualizar productos que consumen insumos.

    - `ingredientes` es una lista de `IngredienteReceta` que indica los insumos
        y cantidades usadas por el producto.
    """

    # Nombre del producto
    nombre: str

    # Precio de venta
    precio: float

    # Ingredientes que componen el producto
    ingredientes: list[IngredienteReceta] = Field(default_factory=list)

    # Nota descriptiva opcional
    nota: str | None = None


class ProductoResp(ProductoCreate):
    """Respuesta de producto con `id` y capaz de construirse desde ORM."""

    id: int
    model_config = ConfigDict(from_attributes=True)


class ProductoUpdate(BaseModel):
    """Campos opcionales para actualizar un producto (parciales permitidos)."""

    nombre: str | None = None
    precio: float | None = None
    ingredientes: list[IngredienteReceta] = Field(default_factory=list)
    nota: str | None = None


class AgregarInsumoReq(BaseModel):
    """Request para operaciones que agregan insumo a un movimiento o ajuste."""

    insumo_id: int
    cantidad: int


class AgregarProductoReq(BaseModel):
    """Request para agregar un producto a una orden (cantidad, notas)."""

    producto_id: int
    cantidad: int
    notas: str | None = None


class AgregarIngredienteReq(BaseModel):
    """Request para añadir un ingrediente a una receta/plantilla."""

    ingrediente_id: int
    cantidad: int
