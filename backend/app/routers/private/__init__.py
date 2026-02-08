"""Private routers (require authentication + admin/owner role).

All routers call Edge Functions / RPCs via EdgeFunctionHelper.
No direct DB access (SQLAlchemy removed).
"""

from fastapi import APIRouter

from . import admin, billing, reports

admin_router = APIRouter(tags=["admin"])

admin_router.include_router(admin.router)
admin_router.include_router(billing.router)
admin_router.include_router(reports.router)

__all__ = ["admin_router"]
