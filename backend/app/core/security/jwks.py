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

import jwt
from fastapi import HTTPException, status
from jwt.jwks_client import PyJWKClient

# Do not call get_settings() at module import time to avoid Pydantic
# ValidationErrors during test collection. Settings are resolved lazily
# inside functions that run at request/test time.


class JWKSManager:
    """Encapsula `PyJWKClient` con una pequeña capa de configuración.

    - Usa las opciones de cache de `PyJWKClient` cuando estén disponibles.
    - Provee `get_signing_key_from_jwt(token)` para uso directo.
    """

    def __init__(
        self, jwks_url: str, ttl: int = 300, max_cached_keys: int = 16
    ) -> None:
        self.jwks_url = jwks_url
        self.ttl = int(ttl or 300)
        self.max_cached_keys = int(max_cached_keys)
        # Configure PyJWKClient with caching lifecycle similar to TTL
        self._client = PyJWKClient(
            self.jwks_url,
            cache_keys=True,
            cache_jwk_set=True,
            max_cached_keys=self.max_cached_keys,
            lifespan=self.ttl,
        )

    def get_signing_key_from_jwt(self, token: str):
        return self._client.get_signing_key_from_jwt(token)


# Module-level JWKS manager (None si no configurado)
jwks_manager: Optional[JWKSManager] = None
# `jwks_manager` remains None until runtime; tests may monkeypatch it.


def decode_supabase_token(token: str) -> Dict[str, Any]:
    """Decodifica y valida un token JWT emitido por Supabase.

    Lanza `HTTPException` en caso de fallo.
    """
    # Resolve the JWKS manager via the package-level attribute at runtime.
    # This allows tests to monkeypatch `backend.app.core.security.jwks_manager`.
    from importlib import import_module

    pkg = import_module("backend.app.core.security")
    pkg_jwks_manager = getattr(pkg, "jwks_manager", None)
    if not pkg_jwks_manager:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SUPABASE_JWKS_URL no configurado",
        )

    try:
        signing_key = pkg_jwks_manager.get_signing_key_from_jwt(token)
        public_key = signing_key.key
    except Exception as exc:  # pragma: no cover - errores de red/clave
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No se pudo obtener la clave JWKS",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    # Resolve settings lazily; if settings cannot be loaded (e.g. during
    # pytest collection) treat audience/issuer as unset.
    try:
        from backend.app.core.config import get_settings as _get_settings

        _settings = _get_settings()
    except Exception:
        _settings = None

    audience = getattr(_settings, "SUPABASE_AUDIENCE", None) if _settings else None
    issuer = getattr(_settings, "SUPABASE_ISSUER", None) if _settings else None

    decode_kwargs: dict[str, object] = {
        "key": public_key,
        # Supabase emite JWT firmados con RS256; no depende del algoritmo usado
        # por tokens internos del backend.
        "algorithms": ["RS256"],
    }
    if audience:
        decode_kwargs["audience"] = audience
    if issuer:
        decode_kwargs["issuer"] = issuer

    try:
        claims = jwt.decode(token, **decode_kwargs)
        if not isinstance(claims, dict):
            raise jwt.PyJWTError("Invalid claims shape")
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
            detail="Audience inválida",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidIssuerError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Issuer inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
