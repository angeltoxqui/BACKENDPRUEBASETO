"""API Routers.

Includes:
- public: Authentication, superadmin, tenant-users (via Edge Functions)
- protected: Tenant-specific business operations (auth required)
- private: Admin, billing, reports (via Edge Functions / RPCs)

All routers use EdgeFunctionHelper — no direct DB access.
All paths follow /api/v1/<module>/... pattern, English-only.
"""

from fastapi import APIRouter

# Import existing routers
from .protected import protected_router
from .public import public_router
from .private import admin_router

# Import new public routers
from .public.superadmin import router as new_superadmin_router
from .public.tenant_users import router as tenant_users_router

api_router = APIRouter(prefix="/api/v1")

# New Edge Functions-based public routes
api_router.include_router(new_superadmin_router, prefix="", tags=["superadmin-edge"])
api_router.include_router(tenant_users_router, prefix="", tags=["tenant-users-edge"])

# Business routes (tenant-specific)
api_router.include_router(protected_router)
api_router.include_router(public_router)

# Admin/private routes (admin, billing, reportes, estados)
api_router.include_router(admin_router)


__all__ = ["api_router"]
