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

import json
import threading
import time
from typing import Any, Dict, Optional

import requests
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from app.core.config import get_settings
from app.database import get_master_db
from app.models.superadmin import SuperAdmin
from sqlalchemy.orm import Session

settings = get_settings()


class JWKSManager:
    """Simple JWKS cache manager.

    - Descarga las claves desde `jwks_url` y las cachea por `ttl` segundos.
    - Provee la clave pública en formato aceptable por PyJWT.
    """

    def __init__(self, jwks_url: Optional[str], ttl: int = 3600) -> None:
        self.jwks_url = jwks_url
        self.ttl = int(ttl or 3600)
        self._keys: Dict[str, Dict[str, Any]] = {}
        self._last: float = 0.0
        self._lock = threading.Lock()

    def _fetch(self) -> None:
        if not self.jwks_url:
            raise RuntimeError("SUPABASE_JWKS_URL not configured in settings")
        resp = requests.get(self.jwks_url, timeout=5)
        resp.raise_for_status()
        jwks = resp.json()
        keys = {k["kid"]: k for k in jwks.get("keys", []) if "kid" in k}
        with self._lock:
            self._keys = keys
            self._last = time.time()

    def _ensure_fresh(self) -> None:
        if time.time() - self._last > self.ttl or not self._keys:
            try:
                self._fetch()
            except Exception:
                # Si falla la recarga y ya tenemos claves, seguimos usando las antiguas.
                if not self._keys:
                    raise

    def get_key(self, kid: str) -> Dict[str, Any]:
        self._ensure_fresh()
        key = self._keys.get(kid)
        if key:
            return key
        # Reintentar forzando refresh
        with self._lock:
            self._fetch()
            key = self._keys.get(kid)
            if not key:
                raise KeyError(f"JWKS key with kid={kid} not found")
            return key

    def get_public_key_for_jwt(self, kid: str) -> Any:
        key = self.get_key(kid)
        # PyJWT acepta la representación JWK en forma string
        jwk_json = json.dumps(key)
        return jwt.algorithms.RSAAlgorithm.from_jwk(jwk_json)


# Instancia global (lazy)
_jwks = JWKSManager(
    getattr(settings, "SUPABASE_JWKS_URL", None),
    int(getattr(settings, "JWKS_CACHE_TTL", 3600)),
)


def decode_supabase_token(token: str) -> Dict[str, Any]:
    """Decodifica y valida un token JWT emitido por Supabase.

    Valida la firma usando JWKS y verifica expiración.
    No valida `aud`/`iss` por defecto — si se requiere, añadir comprobaciones.
    """
    try:
        header = jwt.get_unverified_header(token)
    except Exception as exc:  # pragma: no cover - errores de token mal formado
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido") from exc

    kid = header.get("kid")
    if not kid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token sin kid")

    try:
        public_key = _jwks.get_public_key_for_jwt(kid)
    except KeyError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Clave JWKS no encontrada")
    except Exception as exc:  # errores de red/servicio
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Error fetching JWKS"
        ) from exc

    try:
        # Por seguridad aceptamos RS256 como algoritmo por defecto para Supabase
        claims = jwt.decode(
            token,
            public_key,
            algorithms=[getattr(settings, "ALGORITHM", "RS256")],
            options={"verify_aud": False},
        )
        return claims
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token expirado")
    except InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")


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
        # intentar por username si coincide
        admin = query.filter(SuperAdmin.username == candidate_sub).first()

    if not admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No es superadmin")
    if not admin.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cuenta superadmin desactivada")

    return claims
