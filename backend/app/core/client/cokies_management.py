"""
Manejo de cookies de autenticación HttpOnly seguras.

Este módulo proporciona funciones para:
    - Establecimiento de cookies tras login/refresh
    - Limpieza de cookies tras logout
    - Extracción y validación de usuario desde cookies
"""

from fastapi import HTTPException, Request, Response, status
import json

# from backend.app.core.client.edge_client import get_supabase_client
from backend.app.core.security.jwks import decode_supabase_token


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Establece cookies HttpOnly seguras para tokens de autenticación.
    Paramethers:
        response (Response): objeto Response de FastAPI
        access_token (str): token de acceso (corto plazo)
        refresh_token (str): token de refresh (largo plazo)
    """
    # settings = get_settings()

    # Access token (corto, 1 hora)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=True,  # Solo HTTPS en producción
        samesite="lax",
        path="/",
        max_age=3600,  # 1 hora
    )

    # Refresh token (largo, 30 días, solo para refresh endpoint)
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/api/v1/auth/refresh",  # Solo accesible desde refresh endpoint
        max_age=30 * 24 * 60 * 60,  # 30 días
    )


def clear_auth_cookies(response: Response) -> None:
    """Limpia todas las cookies de autenticación.
    Paramethers:
        response (Response): objeto Response de FastAPI
    Returns:
        None
    """
    response.delete_cookie(
        key="access_token", path="/", secure=True, httponly=True, samesite="lax"
    )
    response.delete_cookie(
        key="refresh_token",
        path="/api/v1/auth/refresh",
        secure=True,
        httponly=True,
        samesite="lax",
    )


def get_current_user_from_cookie(request: Request) -> dict:
    """Dependency para extraer y validar usuario desde cookie access_token.
    Paramethers:
        request (Request): objeto Request de FastAPI
    Returns:
        dict: claims del usuario autenticado
    """
    access_token = request.cookies.get("access_token")
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No access token cookie",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Validar token usando JWKSManager existente
    try:
        claims_token = decode_supabase_token(access_token)
        return claims_token
    except HTTPException as e:
        # Re-raise HTTPExceptions from decode_supabase_token (401/503)
        # 503 = JWKS not configured, 401 = invalid/expired token
        raise HTTPException(
            status_code=e.status_code,
            detail=e.detail,
            headers=json.dumps(e.headers),
        )
    except Exception as e:
        # Fallback for unexpected errors
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token validation failed",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e
