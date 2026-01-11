"""Routers protegidos (requieren autenticación).

Incluye:
- Admin: Productos, insumos, recetas
- orders: Órdenes, detalles
- tables: Mesas
- kitchen: Panel de cocina

"""

from fastapi import APIRouter

from . import admin
from . import billing
from . import reports
from . import states

admin_router = APIRouter(tags=["admin"])

# Nota: los routers hijos ya definen sus propios prefixes (/admin, /billing, /reportes, /ordenes)
admin_router.include_router(admin.router)
admin_router.include_router(billing.router)
admin_router.include_router(reports.router)
admin_router.include_router(states.router)

__all__ = ["admin_router"]
