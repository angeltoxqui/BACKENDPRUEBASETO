"""Schemas relacionados con productos.

Los productos pueden contener una lista de ingredientes (referencias a
insumos con cantidad requerida). Usamos Pydantic v2 (`ConfigDict`) para
las respuestas que se construyen desde ORM.
"""
from typing import List
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field

from .inventory import IngredienteReceta

"""Schemas relacionados con productos.

Cada schema incluye documentación de los campos similar al estilo usado
en `app.models.*` para facilitar mantenimiento y revisiones.
"""


class ProductoCreate(BaseModel):
    """Payload para crear un producto.

    Campos:
    - `nombre` (str): nombre legible del producto.
    - `precio` (float): precio de venta.
    - `ingredientes` (List[IngredienteReceta]): lista de insumos y cantidades.
    - `notas` (Optional[str]): campo libre para observaciones.
    """

    # Nombre legible del producto
    nombre: str

    # Precio de venta (float por compatibilidad con el código actual)
    precio: float

    # Ingredientes que componen el producto (cantidad por insumo)
    ingredientes: list[IngredienteReceta] = Field(default_factory=list)

    # Notas opcionales
    notas: str | None = None


class ProductoResp(ProductoCreate):
    """Respuesta de producto que incluye `id` y se puede construir desde ORM.

    Usar `model_config = ConfigDict(from_attributes=True)` para permitir
    crear este schema directamente desde instancias SQLAlchemy.
    """

    # Identificador único del producto
    id: int
    model_config = ConfigDict(from_attributes=True)


class ProductoUpdate(BaseModel):
    """Campos opcionales para actualizaciones parciales del producto."""

    nombre: str | None = None
    precio: float | None = None
    ingredientes: list[IngredienteReceta] = Field(default_factory=list)
    notas: str | None = None
