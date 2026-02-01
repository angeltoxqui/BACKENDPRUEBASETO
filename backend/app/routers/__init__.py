"""Routers API principales.

Incluye:
- public: Autenticación, superadmin, tenant-users (via Edge Functions)
- protected: Operaciones de negocio tenant-specific
- admin: Gestión interna

NOTA: Los routers públicos ahora usan Edge Functions en lugar de acceso directo a DB.
"""

from fastapi import APIRouter

from .admin import admin_router
from .protected import protected_router
from .public import public_router
from .superadmin import router as superadmin_router

# Import new public routers
from .public.superadmin import router as new_superadmin_router
from .public.tenant_users import router as tenant_users_router

api_router = APIRouter(prefix="/api/v1")

# New Edge Functions-based public routes
api_router.include_router(new_superadmin_router, prefix="", tags=["superadmin-edge"])
api_router.include_router(tenant_users_router, prefix="", tags=["tenant-users-edge"])

# Legacy routes (to be deprecated)
api_router.include_router(superadmin_router, prefix="/legacy")  # Add legacy prefix

# Business routes (tenant-specific)
api_router.include_router(admin_router)
api_router.include_router(protected_router)
api_router.include_router(public_router)


__all__ = ["api_router"]
