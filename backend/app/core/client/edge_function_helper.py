"""
Este módulo provee una interfaz simplificada para llamar a Edge Functions
usando el cliente Supabase existente, con manejo de errores y timeouts.

Contiene las functions call_edge_function que maneja llamadas HTTP a
Edge Functions y call_rpc_function para funciones RPC de PostgreSQL.
"""

from typing import Any, Dict, Optional
import os
import httpx
from fastapi import HTTPException
from backend.app.core.client.edge_client import get_supabase_client
from backend.app.core.client.request_management import get_service_auth_headers
from backend.app.core.config import get_settings
import logging


logger = logging.getLogger(__name__)


class EdgeFunctionHelper:
    """
    Helper para llamadas a Edge Functions de Supabase.
    Provee métodos estáticos/clase para llamar a Edge Functions y funciones RPC.
    Reutiliza arquitectura modular existente (get_settings, get_supabase_client).

    NOTE: Refactorizado para usar @classmethod evitando instanciación en tests.
    """

    @classmethod
    async def call_edge_function(
        cls,
        function_name: str,
        payload: Dict[str, Any],
        timeout: Optional[float] = 30.0,
    ) -> Dict[str, Any]:
        """
        Llama a una Edge Function de Supabase reutilizando cliente y settings existentes.

        Args:
            function_name: Nombre de la Edge Function (ej: "tenant_management")
            payload: Payload JSON a enviar
            timeout: Timeout en segundos (default: 30s)

        Returns:
            Dict[str, Any]: response_data from edge function

        Raises:
            HTTPException: Si hay error de conectividad, timeout o status != 200
        """

        # Build URL using helper to prefer explicit SUPABASE_URL when mocked in tests
        try:
            url = cls._get_function_url(function_name)
        except Exception:
            logger.error("Missing Supabase base url for Edge Functions")
            raise HTTPException(
                status_code=500, detail="Supabase configuration incomplete"
            )
        # Reuse centralized header builder to avoid duplicating key-selection logic
        headers = get_service_auth_headers()

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    url, json=payload, headers=headers, timeout=timeout
                )

                # Log request for debugging
                logger.info(
                    f"Edge Function call: {function_name}, status: {response.status_code}"
                )

                try:
                    response_data = response.json()
                except Exception:
                    response_data = {
                        "error": "Invalid JSON response",
                        "text": response.text,
                    }

                # Raise HTTPException for non-success status codes
                if response.status_code >= 400:
                    error_detail = f"Edge function {function_name} returned {response.status_code}: {response_data.get('error', response.text)}"
                    raise HTTPException(
                        status_code=response.status_code, detail=error_detail
                    )

                # If Edge Function wraps result under `data`, return that for compatibility with tests.
                if isinstance(response_data, dict) and "data" in response_data:
                    return response_data.get("data")
                return response_data

        # excepciones específicas de httpx
        except httpx.TimeoutException:
            logger.error(f"Timeout calling Edge Function: {function_name}")
            raise HTTPException(
                status_code=504, detail=f"Edge function {function_name} timeout"
            )
        except httpx.RequestError as e:
            logger.error(f"Request error calling Edge Function {function_name}: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to call edge function {function_name}: {str(e)}",
            )
        except HTTPException:
            # Re-raise HTTPExceptions from above
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling Edge Function {function_name}: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Internal error calling edge function {function_name}",
            )

    @classmethod
    async def call_rpc_function(cls, function_name: str, params: Dict[str, Any]) -> Any:
        """
        Llama a una función RPC de PostgreSQL reutilizando cliente Supabase existente.

        Args:
            function_name: Nombre de la función RPC (ej: "create_store_tenant")
            params: Parámetros de la función

        Returns:
            Any: response_data from RPC function

        Raises:
            HTTPException: Si hay error en la llamada RPC
        """
        try:
            # Use helper to build RPC URL (prefer explicit SUPABASE_URL)
            url = cls._get_rpc_url(function_name)
        except Exception as e:
            logger.error(f"RPC call failed {function_name}: {e}")
            raise HTTPException(
                status_code=500, detail=f"RPC function {function_name} failed: {str(e)}"
            )

        headers = get_service_auth_headers()

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    url, json=params, headers=headers, timeout=30.0
                )
                try:
                    response_data = resp.json()
                except Exception:
                    response_data = {
                        "error": "Invalid JSON response",
                        "text": resp.text,
                    }

                if resp.status_code >= 400:
                    raise HTTPException(
                        status_code=resp.status_code,
                        detail=f"RPC function {function_name} failed: {response_data}",
                    )

                return response_data

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"RPC call failed {function_name}: {e}")
            raise HTTPException(
                status_code=500, detail=f"RPC function {function_name} failed: {str(e)}"
            )

    @classmethod
    def _get_function_url(cls, function_name: str) -> str:
        settings = get_settings()
        # Prefer explicit SUPABASE_URL if present (tests often set this)
        supabase_url = getattr(settings, "SUPABASE_URL", None)
        effective = getattr(settings, "effective_supabase_url", None)

        base = None
        if isinstance(supabase_url, str) and supabase_url.strip():
            base = supabase_url
        elif isinstance(effective, str) and effective.strip():
            base = effective

        # Fallback to environment variables if settings did not provide one
        if not base:
            env_val = os.environ.get("SUPABASE_URL") or os.environ.get("SB_LOCAL_URL")
            if isinstance(env_val, str) and env_val.strip():
                base = env_val

        if not base:
            raise RuntimeError(
                "Missing SUPABASE_URL or SB_LOCAL_URL for function URL generation"
            )

        return f"{base.rstrip('/')}/functions/v1/{function_name}"

    @classmethod
    def _get_rpc_url(cls, function_name: str) -> str:
        settings = get_settings()
        supabase_url = getattr(settings, "SUPABASE_URL", None)
        effective = getattr(settings, "effective_supabase_url", None)

        base = None
        if isinstance(supabase_url, str) and supabase_url.strip():
            base = supabase_url
        elif isinstance(effective, str) and effective.strip():
            base = effective

        # Fallback to environment variables
        if not base:
            env_val = os.environ.get("SUPABASE_URL") or os.environ.get("SB_LOCAL_URL")
            if isinstance(env_val, str) and env_val.strip():
                base = env_val

        if not base:
            raise RuntimeError(
                "Missing SUPABASE_URL or SB_LOCAL_URL for RPC URL generation"
            )

        return f"{base.rstrip('/')}/rest/v1/rpc/{function_name}"

    # Legacy instance method support for backwards compatibility
    def __init__(self) -> None:
        """
        Inicializa el helper con la configuración necesaria.
        DEPRECATED: Usar métodos de clase directamente.
        """
        self.client = get_supabase_client()
        self.settings = get_settings()

    async def call_edge_function_instance(
        self,
        function_name: str,
        payload: Dict[str, Any],
        timeout: Optional[float] = 30.0,
    ) -> Dict[str, Any]:
        """DEPRECATED: Usar EdgeFunctionHelper.call_edge_function() directamente."""
        return await self.__class__.call_edge_function(function_name, payload, timeout)

    async def call_rpc_function_instance(
        self, function_name: str, params: Dict[str, Any]
    ) -> Any:
        """DEPRECATED: Usar EdgeFunctionHelper.call_rpc_function() directamente."""
        return await self.__class__.call_rpc_function(function_name, params)


# ---------------------------------------------------------------------------
# Compatibility adapters
# Algunos routers importaban funciones top-level `call_edge_function` y
# `call_rpc_function`. Tras refactor a la clase `EdgeFunctionHelper` los
# nombres dejaron de existir como símbolos de módulo; estos adaptadores
# conservan la firma esperada: devuelven (status_code, data).
# ---------------------------------------------------------------------------


async def call_edge_function(
    function_name: str, payload: Dict[str, Any], timeout: Optional[float] = 30.0
) -> tuple:
    """Adapter compat: llama a `EdgeFunctionHelper.call_edge_function` y
    devuelve un par `(status_code, data)` para compatibilidad con routers.
    """
    try:
        data = await EdgeFunctionHelper.call_edge_function(
            function_name, payload, timeout
        )
        return 200, data
    except HTTPException as e:
        status = getattr(e, "status_code", 500) or 500
        detail = e.detail if hasattr(e, "detail") else str(e)
        return status, {"error": detail}
    except Exception as e:
        logger.exception(f"Unhandled error in call_edge_function adapter: {e}")
        return 500, {"error": "Internal error"}


async def call_rpc_function(function_name: str, params: Dict[str, Any]) -> tuple:
    """Adapter compat: llama a `EdgeFunctionHelper.call_rpc_function` y
    devuelve `(status_code, data)`.
    """
    try:
        data = await EdgeFunctionHelper.call_rpc_function(function_name, params)
        return 200, data
    except HTTPException as e:
        status = getattr(e, "status_code", 500) or 500
        detail = e.detail if hasattr(e, "detail") else str(e)
        return status, {"error": detail}
    except Exception as e:
        logger.exception(f"Unhandled error in call_rpc_function adapter: {e}")
        return 500, {"error": "Internal error"}
