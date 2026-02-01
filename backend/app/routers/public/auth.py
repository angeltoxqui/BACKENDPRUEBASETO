"""
Autenticación con Supabase Auth usando cookies HttpOnly seguras.

⚠️ DEPRECATED: Este router será eliminado en favor de Supabase Auth directo.
Los frontends deben migrar a usar Supabase client libraries directamente.

Estado actual:
- Login/logout: MIGRAR → usar Supabase Auth SDK
- Refresh tokens: MIGRAR → manejar via Supabase client
- Registro: MIGRAR → usar Supabase Auth directo

Este módulo se mantiene temporalmente para compatibilidad backward.
Ver PBI-002 para plan de migración completo.
"""

from typing import Annotated
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from backend.app.schemas.public.auth import LoginRequest, RegisterRequest, AuthResponse
from backend.app.core.client.edge_client import get_supabase_client
from backend.app.core.client.cokies_management import (
    set_auth_cookies,
    clear_auth_cookies,
    get_current_user_from_cookie,
)
from backend.app.core.client.request_management import SupabaseRequestManager

router = APIRouter()


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest, response: Response):
    """
    Autenticación con Supabase Auth usando email/password.
    Establece cookies HttpOnly seguras con access_token y refresh_token.

    Paramethers:
        - request (LoginRequest): datos de login (email, password)
        - response (Response): objeto de respuesta para establecer cookies
    Returns:
        - AuthResponse: resultado del login
    """
    try:
        supabase = get_supabase_client()

        # Llamar a Supabase Auth
        auth_response = supabase.auth.sign_in_with_password(
            {
                "email": request.email,
                "password": request.password,
            }
        )

        if auth_response.session is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales inválidas",
            )

        session = auth_response.session
        user = auth_response.user

        # Establecer cookies seguras
        set_auth_cookies(response, session.access_token, session.refresh_token)

        return AuthResponse(message="Login exitoso", user_id=user.id if user else None)

    except Exception as e:
        # Manejar errores de Supabase
        if "Invalid login credentials" in str(e):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales inválidas",
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error de autenticación: {str(e)}",
        )


@router.post("/refresh", response_model=AuthResponse)
async def refresh_session(request: Request, response: Response):
    """
    Renueva tokens usando refresh_token cookie.
    Llama a Supabase token endpoint para rotar tokens y actualiza cookies.
    Paramethers:
        - request (Request): objeto de solicitud para leer cookies
        - response (Response): objeto de respuesta para establecer cookies
    Returns:
        - AuthResponse: resultado del refresh
    """
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token"
        )

    mgr = SupabaseRequestManager()

    try:
        # Use publishable/anon key by default to emulate client behavior
        token_data = await mgr.post_token_refresh(
            refresh_token, prefer_publishable=True
        )

        # Establecer nuevas cookies
        set_auth_cookies(
            response,
            token_data["access_token"],
            token_data["refresh_token"],
        )

        return AuthResponse(message="Tokens renovados")

    except httpx.HTTPStatusError:
        # Limpiar cookies si refresh falla
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido",
        )
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Error conectando con Supabase",
        )
    except Exception as e:
        # Fallback generic error
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post("/logout", response_model=AuthResponse)
async def logout(
    request: Request,
    response: Response,
    current_user: Annotated[dict, Depends(get_current_user_from_cookie)],
):
    """
    Cierra sesión revocando refresh token y limpiando cookies.
    """
    """
    Logout híbrido: intenta revocar en Supabase si es posible,
    pero siempre limpia cookies locales.
    """
    try:
        # Intentar logout en Supabase (mejor esfuerzo)
        supabase = get_supabase_client()
        supabase.auth.sign_out()
    except Exception:
        # Ignorar errores - logout local siempre funciona
        print("Warning: fallo al revocar sesión en Supabase")
        print(f"User ID: {current_user.get('sub')}")

    # Limpiar cookies (siempre)
    clear_auth_cookies(response)
    return AuthResponse(message="Logout completado")


@router.post(
    "/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED
)
async def register(request: RegisterRequest):
    """
    Registro de usuario usando Supabase Auth.

    Paramethers:
        - request (RegisterRequest): datos de registro (email, password)
    Returns:
        - AuthResponse: resultado del registro

    Nota: No establece cookies automáticamente - usuario debe hacer login después.
    """
    try:
        supabase = get_supabase_client()

        # Registrar en Supabase
        auth_response = supabase.auth.sign_up(
            {
                "email": request.email,
                "password": request.password,
            }
        )

        if auth_response.user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Error en el registro"
            )

        return AuthResponse(
            message="Usuario registrado. Verifica tu email si es requerido.",
            user_id=auth_response.user.id,
        )

    except Exception as e:
        if "User already registered" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El usuario ya está registrado",
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error de registro: {str(e)}",
        )


@router.get("/me", response_model=AuthResponse)
async def get_current_user(
    current_user: Annotated[dict, Depends(get_current_user_from_cookie)],
):
    """
    Obtiene información del usuario autenticado desde el token JWT.
    Paramethers:
        - current_user (dict): información del usuario extraída del token
    Returns:
        - AuthResponse: información del usuario autenticado
    """
    return AuthResponse(message="Usuario autenticado", user_id=current_user.get("sub"))
