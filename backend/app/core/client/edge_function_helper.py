"""
Este módulo provee una interfaz simplificada para llamar a Edge Functions
usando el cliente Supabase existente, con manejo de errores y timeouts.

Contiene las functions call_edge_function que maneja llamadas HTTP a
Edge Functions y call_rpc_function para funciones RPC de PostgreSQL.
"""

from typing import Any, Dict, Optional
import asyncio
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

        # Reutilizar get_settings() de arquitectura modular
        settings = get_settings()

        # Usar las variables de entorno configuradas (SB_LOCAL_URL o SUPABASE_URL)
        import os

        base_url = os.environ.get("SB_LOCAL_URL") or settings.SUPABASE_URL
        if not base_url:
            logger.error("Missing Supabase base url for Edge Functions")
            raise HTTPException(
                status_code=500, detail="Supabase configuration incomplete"
            )

        url = f"{base_url.rstrip('/')}/functions/v1/{function_name}"
        # Reuse centralized header builder to avoid duplicating key-selection logic
        headers = get_service_auth_headers(content_type="application/json")

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(url, json=payload, headers=headers)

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
                status_code=503,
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
            # Reutilizar get_supabase_client de arquitectura modular
            client = get_supabase_client()

            def _rpc_call():
                """
                Realiza la llamada RPC de forma síncrona.
                Returns:
                    - response data
                """
                return client.rpc(function_name, params).execute()

            response = await asyncio.to_thread(_rpc_call)

            return response.data

        except Exception as e:
            logger.error(f"RPC call failed {function_name}: {e}")
            raise HTTPException(
                status_code=500, detail=f"RPC function {function_name} failed: {str(e)}"
            )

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
