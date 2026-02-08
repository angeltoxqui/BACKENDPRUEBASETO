"""Seguridad central: JWKS cacheado y decodificación de tokens.

Este módulo proporciona:
- `JWKSManager`: descarga y cachea el JWKS del proveedor (SUPABASE_JWKS_URL).
- `decode_supabase_token(token)`: decodifica y valida un JWT usando la clave
    pública JWKS.

Notas:
- Usa `PyJWT` y `PyJWKClient` para obtener la clave pública desde el JWKS.
- Lanza `HTTPException` con códigos adecuados cuando falla la validación.
"""

from __future__ import annotations

from typing import Any, Dict, Optional
import logging

import jwt
from fastapi import HTTPException, status
from jwt.jwks_client import PyJWKClient

# Do not call get_settings() at module import time to avoid Pydantic
# ValidationErrors during test collection. Settings are resolved lazily
# inside functions that run at request/test time.


class JWKSManager:
    """Manager para descargar y cachear el JWKS desde una URL.

    Parameters:
        jwks_url (str): URL del JWKS de Supabase
        ttl (int): tiempo de cache en segundos
        max_cached_keys (int): número máximo de claves a cachear
    """

    def __init__(
        self, jwks_url: str, ttl: int = 300, max_cached_keys: int = 16
    ) -> None:
        """Inicializa el manager con configuración JWKS optimizada para Supabase.

        Parameters:
            jwks_url (str): URL del endpoint JWKS
            ttl (int): tiempo de vida del cache en segundos
            max_cached_keys (int): límite de claves en cache
        """
        self.jwks_url = jwks_url
        self.ttl = int(ttl or 300)

        # Configurar PyJWKClient con cache optimizado para Supabase
        self._client = PyJWKClient(
            jwks_url,
            cache_keys=True,
            cache_jwk_set=True,
            max_cached_keys=max_cached_keys,
            # cache_jwk_set=True,  # Removed - not a valid parameter
        )

    def get_signing_key_from_jwt(self, token: str):
        """Obtiene la clave de firma para validar el JWT.

        Parameters:
            token (str): JWT del cual extraer el key ID

        Returns:
            PyJWK: clave de firma correspondiente al token

        Raises:
            PyJWKClientError: si no puede obtener la clave del JWKS
        """
        return self._client.get_signing_key_from_jwt(token)


# Module-level JWKS manager (None si no configurado)
jwks_manager: Optional[JWKSManager] = None
# `jwks_manager` remains None until runtime; tests may monkeypatch it.


def init_jwks_manager(settings) -> None:
    """Inicializa el jwks_manager global desde configuración de aplicación.

    Debe llamarse al startup de la aplicación para configurar validación JWT.

    Parameters:
        settings: configuración con SUPABASE_JWKS_URL y JWKS_CACHE_TTL

    Note:
        Si SUPABASE_JWKS_URL no está configurada, el manager queda como None
        y decode_supabase_token devolverá 503 Service Unavailable.
    """
    global jwks_manager

    # Usar effective_jwks_url que prioriza SB_LOCAL_URL sobre SUPABASE_JWKS_URL
    jwks_url = getattr(settings, "effective_jwks_url", None) or getattr(
        settings, "SUPABASE_JWKS_URL", None
    )
    jwks_ttl = getattr(settings, "JWKS_CACHE_TTL", 300)

    if not jwks_url:
        logging.getLogger("uvicorn.error").warning(
            "SUPABASE_JWKS_URL no configurada - autenticación JWT no disponible"
        )
        jwks_manager = None
        return

    try:
        jwks_manager = JWKSManager(jwks_url, ttl=jwks_ttl)
        logging.getLogger("uvicorn.error").info(
            f"JWKS manager inicializado: {jwks_url[:50]}... (TTL: {jwks_ttl}s)"
        )
    except Exception as e:
        logging.getLogger("uvicorn.error").error(
            f"Error al inicializar JWKS manager: {e}"
        )
        jwks_manager = None


def get_jwks_manager() -> JWKSManager:
    """Obtiene el manager JWKS inicializado o lanza error 503.

    Returns:
        JWKSManager: instancia inicializada del manager

    Raises:
        HTTPException: 503 si no fue inicializado en startup
    """
    if jwks_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWKS no configurado - verificar SUPABASE_JWKS_URL en variables de entorno",
        )
    return jwks_manager


def decode_supabase_token(token: str) -> Dict[str, Any]:
    """Decodifica y valida JWT de Supabase usando JWKS cacheado.

    Esta función es usada por cookies_management.get_current_user_from_cookie()
    y otros módulos de autenticación del sistema.

    Parameters:
        token (str): JWT access_token de Supabase

    Returns:
        Dict[str, Any]: claims del token validado (sub, aud, exp, etc.)

    Raises:
        HTTPException:
            - 503 si JWKS no está configurado
            - 401 si token es inválido/expirado/malformado
    """
    # Obtener manager inicializado (puede lanzar 503)
    manager = get_jwks_manager()

    try:
        # Extraer clave pública desde JWKS
        signing_key = manager.get_signing_key_from_jwt(token)
        public_key = signing_key.key
    except Exception as exc:
        # Error de red, clave no encontrada, etc.
        logging.getLogger("uvicorn.error").debug(
            f"JWKS key lookup failed: {type(exc).__name__}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No se pudo verificar la firma del token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    # Configuración para validación JWT específica de Supabase
    # PyJWT v2.x+: verify_aud/verify_iss van en 'options', NO como kwargs top-level
    decode_kwargs: Dict[str, Any] = {
        "key": public_key,
        "algorithms": ["RS256", "ES256"],
        "options": {
            "verify_aud": False,
            "verify_iss": False,
        },
    }

    # Intentar obtener audience/issuer de configuración si disponible
    try:
        from backend.app.core.config import get_settings

        settings = get_settings()

        audience = getattr(settings, "SUPABASE_AUDIENCE", None)
        issuer = getattr(settings, "SUPABASE_ISSUER", None)

        if audience:
            decode_kwargs["audience"] = audience
            decode_kwargs["options"]["verify_aud"] = True
        if issuer:
            decode_kwargs["issuer"] = issuer
            decode_kwargs["options"]["verify_iss"] = True

    except Exception:
        # Si no se puede cargar settings, continuar sin verificación aud/iss
        logging.getLogger("uvicorn.error").debug(
            "Settings no disponibles para validación aud/iss - continuando sin verificación"
        )

    # Decodificar y validar JWT
    try:
        claims = jwt.decode(token, **decode_kwargs)
        if not isinstance(claims, dict):
            raise jwt.PyJWTError("Claims inválidos")
        return claims

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidAudienceError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Audience del token inválida",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidIssuerError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Issuer del token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError as exc:
        logging.getLogger("uvicorn.error").debug(
            f"JWT validation failed: {type(exc).__name__}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token malformado o inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
