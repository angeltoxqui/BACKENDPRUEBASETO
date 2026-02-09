"""Dependencias FastAPI para autenticación y autorización.

Este módulo expone:
- `get_current_user`: valida el `Authorization: Bearer <token>` y devuelve los claims.
- `get_current_superadmin`: valida que el usuario exista en `public.superadmins` via Supabase.

Las funciones delegan la verificación criptográfica a `decode_supabase_token`
definida en `app.core.security.jwks`.
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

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
) -> Dict[str, Any]:
    """Dependency que asegura que el usuario es superadmin.

    Valida contra `public.superadmins.user_id` usando Supabase client.
    Si no se encuentra o está inactivo, lanza 403.
    """
    candidate_sub = claims.get("sub")
    if not candidate_sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Claims inválidos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        from backend.app.core.client.edge_client import get_supabase_client

        client = get_supabase_client()
        result = (
            client.from_("superadmins")
            .select("user_id, is_active")
            .eq("user_id", candidate_sub)
            .maybe_single()
            .execute()
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo validar superadmin (Supabase no disponible)",
        )

    if result is None or not getattr(result, "data", None):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No es superadmin")

    is_active = result.data.get("is_active", True)
    if not is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cuenta superadmin desactivada")

    # Marcar explícitamente el rol superadmin para validadores de contexto aguas arriba
    claims = dict(claims)
    claims["role"] = "superadmin"
    claims["is_superadmin"] = True
    return claims
