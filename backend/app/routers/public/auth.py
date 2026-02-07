"""
Autenticación con Supabase Auth usando cookies HttpOnly seguras.

Este router integra Supabase Auth con FastAPI proporcionando:
- Login/logout con email/password
- Refresh de tokens automático
- Registro de usuarios
- Cookies seguras HttpOnly para manejo de sesiones

Para aplicaciones frontend:
- Opción 1 (recomendada): Usar Supabase client libraries directamente
- Opción 2 (legacy/SSR): Usar estos endpoints con cookies HttpOnly

Roadmap PBI-002:
- [ ] Migrar a Edge Functions para operaciones sensibles
- [ ] Agregar soporte para OAuth providers
- [ ] Implementar rate limiting por IP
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

    Args:
        request: LoginRequest con email y password
        response: Response de FastAPI para establecer cookies

    Returns:
        AuthResponse con mensaje y user_id

    Raises:
        HTTPException: 401 si credenciales inválidas
        HTTPException: 500 si error en Supabase

    Example:
        ```json
        POST /api/v1/public/auth/login
        {
            "email": "user@example.com",
            "password": "securepassword"
        }
        ```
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

    Args:
        request: Request HTTP con refresh_token cookie
        response: Response para actualizar cookies

    Returns:
        AuthResponse con mensaje de éxito

    Raises:
        HTTPException: 401 si refresh_token inválido o faltante
        HTTPException: 503 si error conectando con Supabase

    Example:
        ```bash
        POST /api/v1/public/auth/refresh
        Cookie: refresh_token=<token>
        ```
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
    Cierra sesión revocando refresh token en Supabase y limpiando cookies.

    Logout híbrido: intenta revocar en Supabase si es posible,
    pero siempre limpia cookies locales (fail-safe).

    Args:
        request: Request HTTP
        response: Response para limpiar cookies
        current_user: Usuario actual (inyectado por dependencia)

    Returns:
        AuthResponse con mensaje de logout completado

    Example:
        ```bash
        POST /api/v1/public/auth/logout
        Authorization: Bearer <access_token>
        ```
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

    Args:
        request: RegisterRequest con email y password

    Returns:
        AuthResponse con mensaje y user_id

    Raises:
        HTTPException: 409 si usuario ya registrado
        HTTPException: 400 si error en el registro
        HTTPException: 500 si error interno

    Notes:
        - No establece cookies automáticamente
        - Usuario debe hacer login después del registro
        - Puede requerir verificación de email según config de Supabase

    Example:
        ```json
        POST /api/v1/public/auth/register
        {
            "email": "newuser@example.com",
            "password": "securepassword123"
        }
        ```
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
