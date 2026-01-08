"""Schemas para mesas, ordenes y detalle de orden.

Documentación y modelos para intercambio con la API. Los `*Resp`
están configurados con `ConfigDict(from_attributes=True)` para poder
serializar directamente desde instancias ORM.
"""
from datetime import datetime
from typing import List
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class MesaBase(BaseModel):
    """Campos básicos de una mesa.

    Columnas / Campos:
    - `nombre` (str): identificador legible de la mesa (p.ej. 'Mesa 1').
    - `notas` (Optional[str]): observaciones o ubicación.
    """

    # Nombre o etiqueta de la mesa
    nombre: str

    # Notas opcionales sobre la mesa
    notas: str | None = None


class MesaCreate(MesaBase):
    """Payload para crear una nueva mesa."""


class MesaResp(MesaBase):
    """Respuesta de mesa con `id` y estado de ocupación.

    Campos:
    - `id` (int): identificador de la mesa en la BD.
    - `ocupada` (bool): estado de ocupación.
    """

    # Identificador de la mesa
    id: int

    # Indica si la mesa está ocupada
    ocupada: bool = False

    # Permite construir el schema desde instancias ORM
    model_config = ConfigDict(from_attributes=True)


class DetalleOrdenCreate(BaseModel):
    """Payload para crear un item en una orden.

    Campos:
    - `producto_id` (int): id del producto añadido.
    - `cantidad` (int): unidades del producto (por defecto 1).
    - `notas` (Optional[str]): observaciones para el item.
    """

    # FK/ID del producto agregado a la orden
    producto_id: int

    # Cantidad de unidades del producto
    cantidad: int = 1

    # Notas específicas para este item
    notas: str | None = None


class DetalleOrdenResp(DetalleOrdenCreate):
    # Identificador del detalle de orden
    id: int

    # Repetimos producto_id para claridad en la respuesta
    producto_id: int

    # Construible desde ORM
    model_config = ConfigDict(from_attributes=True)


class OrdenCreate(BaseModel):
    """Payload para abrir una orden asociada a una mesa.

    Campos:
    - `mesa_id` (int): id de la mesa donde se abre la orden.
    """

    # FK/ID de la mesa
    mesa_id: int


class OrdenResp(BaseModel):
    """Respuesta que representa una orden completa.

    Columnas / Campos:
    - `id` (int): identificador de la orden.
    - `mesa_id` (int): id de la mesa asociada.
    - `estado` (str): estado de la orden (ej. 'abierta', 'cerrada').
    - `fecha_creacion` (datetime): timestamp de creación.
    - `total` (float): total calculado de la orden.
    - `propina` (float): propina aplicada.
    - `items` (List[DetalleOrdenResp]): lista de items en la orden.
    """

    # Identificador de la orden
    id: int

    # ID de la mesa asociada
    mesa_id: int

    # Estado de la orden
    estado: str

    # Cliente asociado (opcional)
    cliente_id: int | None = None

    # Fecha de creación (timestamp)
    fecha_creacion: datetime

    # Totales monetarios (float por compatibilidad actual)
    total: float
    propina: float

    # Datos de facturación
    tipo_pago: str | None = None
    es_factura_electronica: bool = False

    # Items que componen la orden
    items: list[DetalleOrdenResp] = Field(default_factory=list)

    # Construible desde ORM
    model_config = ConfigDict(from_attributes=True)
