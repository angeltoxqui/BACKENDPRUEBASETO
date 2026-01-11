"""Routers protegidos (requieren autenticación).

Incluye:
- inventory: Productos, insumos, recetas
- orders: Órdenes, detalles
- tables: Mesas
- kitchen: Panel de cocina
"""

from fastapi import APIRouter

from . import inventory
from . import kitchen
from . import orders
from . import tables

protected_router = APIRouter(tags=["protected"])

protected_router.include_router(inventory.router, prefix="/inventory")
protected_router.include_router(orders.router, prefix="/orders")
protected_router.include_router(tables.router, prefix="/tables")
protected_router.include_router(kitchen.router, prefix="/kitchen")

__all__ = ["protected_router"]
