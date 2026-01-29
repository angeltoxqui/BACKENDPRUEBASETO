"""Routers protegidos (requieren autenticación).

Incluye:
- inventory: Productos, insumos, recetas
- orders: Órdenes, detalles
- tables: Mesas
- kitchen: Panel de cocina
"""

from fastapi import APIRouter

from backend.app.core.security import get_current_user
from fastapi import Depends

from . import kitchen
from .cashier import router as cashier_router
from .inventory import router as inventory_router
from .orders import router as orders_router
from .products import router as products_router
from .reports import router as reports_router
from .tables import router as tables_router

protected_router = APIRouter(
    tags=["protected"],
    dependencies=[Depends(get_current_user)],
)

protected_router.include_router(inventory_router, prefix="/inventory")
protected_router.include_router(orders_router, prefix="/orders")
protected_router.include_router(tables_router, prefix="/tables")
protected_router.include_router(products_router, prefix="/products")
protected_router.include_router(cashier_router, prefix="/cashier")
protected_router.include_router(reports_router, prefix="/reports")
protected_router.include_router(kitchen.router, prefix="/kitchen")

__all__ = ["protected_router"]
