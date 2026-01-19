"""Routers protegidos (requieren autenticación).

Incluye:
- inventory: Productos, insumos, recetas
- orders: Órdenes, detalles
- tables: Mesas
- kitchen: Panel de cocina
"""

from fastapi import APIRouter

from .admin import admin_router
from .protected import protected_router
from .public import public_router
from .superadmin import router as superadmin_router

api_router = APIRouter(prefix="/api/v1")

# SuperAdmin routes (global, multi-tenant management)
api_router.include_router(superadmin_router)

# Business routes (tenant-specific)
api_router.include_router(admin_router)
api_router.include_router(protected_router)
api_router.include_router(public_router)


__all__ = ["api_router"]
