"""Tenant middleware para resolver tenant por Host o header.

Setea `request.state.tenant_schema` y `request.state.tenant_id` cuando es posible.
Si `TENANT_HOST_MAP_JSON` no está configurado, no impone resolución.
"""

from __future__ import annotations

import json
import logging

from fastapi import Request
from sqlalchemy import text
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.config import get_settings
from app.database import _get_master_engine


class TenantMiddleware(BaseHTTPMiddleware):
    """Resuelve el tenant y lo guarda en `request.state`.

    Flujo:
    - Si el path es público (health/docs/openapi/superadmin), no aplica.
    - Si hay header `TENANT_HEADER`, lo usa como `tenant_schema`.
    - Si no hay header, intenta resolver por `Host` con `TENANT_HOST_MAP_JSON`.
    - Si hay master DB, valida estado en `public.tenants`.
    """

    def __init__(self, app):
        super().__init__(app)
        # Do not call get_settings() at import time; load lazily in dispatch
        self._settings = None
        self._logger = logging.getLogger(__name__)

    def _is_exempt_path(self, request: Request) -> bool:
        path = request.url.path
        if request.method == "OPTIONS":
            return True
        if path in {"/health", "/openapi.json"}:
            return True
        if path.startswith("/docs") or path.startswith("/redoc"):
            return True
        if path.startswith("/api/v1/superadmin"):
            return True
        return False

    def _parse_host(self, raw_host: str | None) -> str | None:
        if not raw_host:
            return None
        host = raw_host.split(":", 1)[0].strip().lower()
        return host or None

    def _load_host_map(self) -> dict[str, str]:
        settings = self._settings or get_settings()
        raw = getattr(settings, "TENANT_HOST_MAP_JSON", None)
        if not raw:
            return {}
        if isinstance(raw, dict):
            return {str(k).lower(): str(v) for k, v in raw.items()}
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return {str(k).lower(): str(v) for k, v in parsed.items()}
        except Exception as exc:
            self._logger.warning("Invalid TENANT_HOST_MAP_JSON: %s", exc)
        return {}

    def _extract_tenant_id(self, tenant_schema: str) -> int | None:
        if tenant_schema.startswith("tenant_"):
            suffix = tenant_schema[len("tenant_") :]
            if suffix.isdigit():
                return int(suffix)
        return None

    def _validate_tenant_status(self, tenant_schema: str) -> tuple[bool, str | None]:
        engine = _get_master_engine()
        if engine is None:
            return True, None
        if engine.dialect.name == "sqlite":
            return True, None
        try:
            with engine.connect() as conn:
                row = conn.execute(
                    text(
                        "SELECT status FROM public.tenants "
                        "WHERE schema_name = :schema"
                    ),
                    {"schema": tenant_schema},
                ).fetchone()
        except Exception as exc:
            self._logger.warning("Tenant status validation skipped: %s", exc)
            return True, None

        if row is None:
            return False, "not_found"
        status = str(row[0]).lower()
        if status == "suspended":
            return False, "suspended"
        return True, None

    async def dispatch(self, request: Request, call_next):
        if self._is_exempt_path(request):
            return await call_next(request)

        settings = self._settings or get_settings()
        header_name = getattr(settings, "TENANT_HEADER", "X-Tenant-Id")
        header_value = request.headers.get(header_name)

        tenant_schema = header_value.strip() if header_value else None
        host_map = self._load_host_map()

        if not tenant_schema:
            host = self._parse_host(request.headers.get("host"))
            if host and host_map:
                tenant_schema = host_map.get(host)

        # Si no hay mapeo configurado, no imponemos tenancy.
        if not tenant_schema and not host_map and not header_value:
            return await call_next(request)

        if not tenant_schema:
            return JSONResponse({"detail": "Tenant no encontrado"}, status_code=404)

        is_valid, reason = self._validate_tenant_status(tenant_schema)
        if not is_valid:
            if reason == "suspended":
                return JSONResponse({"detail": "Tenant suspendido"}, status_code=403)
            return JSONResponse({"detail": "Tenant no encontrado"}, status_code=404)

        request.state.tenant_schema = tenant_schema
        request.state.tenant_id = self._extract_tenant_id(tenant_schema)
        self._logger.debug("Tenant resuelto: %s", tenant_schema)

        return await call_next(request)
