"""Routers protegidos (requieren autenticación).

Todos los routers llaman a Edge Functions / RPCs via EdgeFunctionHelper.
No hay acceso directo a BD (SQLAlchemy eliminado).
"""

from fastapi import APIRouter, Depends

from backend.app.core.security import get_current_user

from . import kitchen
from .cashier import router as cashier_router
from .inventory import router as inventory_router
from .orders import router as orders_router
from .products import router as products_router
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
protected_router.include_router(kitchen.router, prefix="/kitchen")

__all__ = ["protected_router"]
