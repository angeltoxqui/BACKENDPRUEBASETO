"""Dependencias FastAPI para autenticación y autorización.

Este módulo expone:
- `get_current_user`: valida el `Authorization: Bearer <token>` y devuelve los claims.
- `get_current_superadmin`: valida que el usuario exista en `public.superadmins`.

Las funciones delegan la verificación criptográfica a `decode_supabase_token`
definida en `app.core.security.jwks`.
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.database import get_master_db
from backend.app.models.superadmin import SuperAdmin
from sqlalchemy.orm import Session

from .jwks import decode_supabase_token

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Dict[str, Any]:
    """Dependency que retorna los claims del usuario autenticado.

    Lanza `HTTPException(401)` si el token no es válido.
    """
    token = credentials.credentials
    claims = decode_supabase_token(token)
    # Minimal shape validation
    if not isinstance(claims, dict) or "sub" not in claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Claims inválidos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return claims


def get_current_superadmin(
    claims: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_master_db),
) -> Dict[str, Any]:
    """Dependency que asegura que el usuario es superadmin.

    Valida contra `public.superadmins.user_id` usando el claim `sub` (UUID).
    Si no se encuentra o está inactivo, lanza 403.
    """
    candidate_sub = claims.get("sub")
    if not candidate_sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Claims inválidos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    admin = db.query(SuperAdmin).filter(SuperAdmin.user_id == candidate_sub).first()

    if not admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No es superadmin")
    try:
        if not admin.is_active:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, "Cuenta superadmin desactivada"
            )
    except AttributeError:
        # Missing or renamed attribute: fail closed
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cuenta superadmin desactivada")

    return claims
