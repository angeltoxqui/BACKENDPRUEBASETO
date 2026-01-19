"""
Routers publicos del backend de la aplicación.(Sin autenticación)

Incluye:
- auth: Login, logout, registro de usuarios.
"""

from fastapi import APIRouter

from . import auth

public_router = APIRouter(tags=["public"])

public_router.include_router(auth.router, prefix="/auth")

__all__ = ["public_router"]
