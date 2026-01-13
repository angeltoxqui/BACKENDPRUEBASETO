"""Seguridad central: validación de JWT vía JWKS (Supabase).

Este módulo proporciona:
- `JWKSManager`: descarga y cachea el JWKS del proveedor (SUPABASE_JWKS_URL).
- `decode_supabase_token(token)`: decodifica y valida un JWT usando la clave pública JWKS.
- Dependencias FastAPI: `get_current_user` y `get_current_superadmin`.

Notas:
- Usa `PyJWT` (ya presente en `requirements.txt`) y `requests`.
- No asume que `SUPABASE_JWKS_URL` esté definido; si falta, las funciones lanzan errores claros.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.core.config import get_settings
from app.database import get_master_db
from app.models.superadmin import SuperAdmin
from sqlalchemy.orm import Session

import threading
import time

settings = get_settings()


# JWKS manager with TTL-based refresh
class JWKSManager:
    def __init__(self, jwks_url: str, ttl: int = 300) -> None:
        self.jwks_url = jwks_url
        self.ttl = int(ttl or 300)
        self._client: Optional[PyJWKClient] = None
        self._last_refresh: float = 0.0
        self._lock = threading.Lock()

    def _refresh(self) -> None:
        # Recreate the PyJWKClient (it will fetch JWKS lazily)
        self._client = PyJWKClient(self.jwks_url)
        self._last_refresh = time.time()

    def _ensure_client(self) -> PyJWKClient:
        if self._client is None or (time.time() - self._last_refresh) > self.ttl:
            with self._lock:
                if (
                    self._client is None
                    or (time.time() - self._last_refresh) > self.ttl
                ):
                    self._refresh()
        return self._client  # type: ignore[return-value]

    def get_signing_key_from_jwt(self, token: str):
        client = self._ensure_client()
        return client.get_signing_key_from_jwt(token)


# Create a module-level JWKS manager if URL configured
jwks_manager: Optional[JWKSManager] = None
jwks_url = getattr(settings, "SUPABASE_JWKS_URL", None)
if jwks_url:
    jwks_manager = JWKSManager(jwks_url, getattr(settings, "JWKS_CACHE_TTL", 300))


def decode_supabase_token(token: str) -> Dict[str, Any]:
    """Decodifica y valida un token JWT emitido por Supabase.

    Valida la firma usando JWKS y verifica expiración.
    No valida `aud`/`iss` por defecto — si se requiere, añadir comprobaciones.
    """
    # Ensure JWKS manager available
    if not jwks_manager:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SUPABASE_JWKS_URL no configurado",
        )

    try:
        signing_key = jwks_manager.get_signing_key_from_jwt(token)
        public_key = signing_key.key
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No se pudo obtener la clave JWKS",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    # Preparar parámetros opcionales de validación (aud/iss)
    audience = getattr(settings, "SUPABASE_AUDIENCE", None)
    issuer = getattr(settings, "SUPABASE_ISSUER", None)

    decode_kwargs = {
        "key": public_key,
        "algorithms": [getattr(settings, "ALGORITHM", "RS256")],
    }
    if audience:
        decode_kwargs["audience"] = audience
    if issuer:
        decode_kwargs["issuer"] = issuer

    try:
        claims = jwt.decode(token, **decode_kwargs)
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


# FastAPI dependencies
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

    Busca en `public.superadmins` por `email` o `username` según lo disponible
    en los claims. Si no se encuentra, lanza 403.
    """
    candidate_email = claims.get("email")
    candidate_sub = claims.get("sub")

    query = db.query(SuperAdmin)
    admin = None
    if candidate_email:
        admin = query.filter(SuperAdmin.email == candidate_email).first()
    if not admin and candidate_sub:
        admin = query.filter(SuperAdmin.username == candidate_sub).first()

    if not admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No es superadmin")
    if not getattr(admin, "is_active", True):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cuenta superadmin desactivada")

    return claims
