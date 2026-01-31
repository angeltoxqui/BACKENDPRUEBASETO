"""
Manager para llamadas HTTP a endpoints de Supabase que requieren
manejo especial de headers y tokens.
"""

from typing import Dict
import os
import httpx
from backend.app.core.config import get_settings


class SupabaseRequestManager:
    """
    Manager para llamadas HTTP a endpoints de Supabase que requieren
    manejo especial de headers y tokens.
    Paramethers:
        - None
    Returns:
        - SupabaseRequestManager: instancia del manager
    """

    def __init__(self) -> None:
        """
        Inicializa el manager con la configuración de Supabase.
        Paramethers:
            - None
        Returns:
            - None
        """
        self.settings = get_settings()

    def _select_apikey(self, prefer_publishable: bool = True) -> str:
        """
        Selecciona la API key adecuada según el contexto.
        Paramethers:
            - prefer_publishable (bool): si es True, prefiere la clave publicable/anon.
        Returns:
            - str: la clave API seleccionada.
        """
        # Local overrides (dev helpers)
        if prefer_publishable:
            local_pub = os.environ.get("SB_LOCAL_PUBLISHABLE_KEY")
            if local_pub:
                return local_pub
            pub = getattr(self.settings, "SUPABASE_PUBLISHABLE_KEY", None)
            if pub:
                return pub

        # anon fallback
        local_anon = os.environ.get("SB_LOCAL_ANON_KEY")
        if local_anon:
            return local_anon
        anon = getattr(self.settings, "SUPABASE_ANON_KEY", None)
        if anon:
            return anon

        # last resort: service role (should only be used server-side)
        svc = getattr(self.settings, "SUPABASE_SERVICE_ROLE_KEY", None)
        if svc:
            return svc

        raise RuntimeError("No Supabase API key available (anon/publishable/service).")

    def _build_headers(self, prefer_publishable: bool = True) -> Dict[str, str]:
        """
        Construye los headers HTTP necesarios para llamadas a Supabase.
        Paramethers:
            - prefer_publishable (bool): si es True, prefiere la clave publicable/anon.
        Returns:
            - Dict[str, str]: diccionario de headers HTTP.
        """
        key = self._select_apikey(prefer_publishable=prefer_publishable)
        return {
            "apikey": key,
            "Content-Type": "application/x-www-form-urlencoded",
        }

    async def post_token_refresh(
        self, refresh_token: str, prefer_publishable: bool = True, timeout: float = 10.0
    ) -> Dict:
        """
        Realiza una llamada POST al endpoint de refresh de tokens de Supabase.
        Paramethers:
            - refresh_token (str): el refresh token a usar.
            - prefer_publishable (bool): si es True, prefiere la clave publicable/anon.
            - timeout (float): tiempo máximo de espera para la solicitud.
        Returns:
            - Dict: respuesta JSON del endpoint de Supabase.
        """
        url = f"{self.settings.SUPABASE_URL}/auth/v1/token"
        headers = self._build_headers(prefer_publishable=prefer_publishable)
        data = {"grant_type": "refresh_token", "refresh_token": refresh_token}

        async with httpx.AsyncClient() as client:
            resp = await client.post(url, headers=headers, data=data, timeout=timeout)
            resp.raise_for_status()
            return resp.json()

    # Small sync wrapper for convenience in sync contexts
    def post_token_refresh_sync(
        self, refresh_token: str, prefer_publishable: bool = True, timeout: float = 10.0
    ) -> Dict:
        """
        Versión síncrona de post_token_refresh para contextos sync.
        Paramethers:
            - refresh_token (str): el refresh token a usar.
            - prefer_publishable (bool): si es True, prefiere la clave publicable/anon.
            - timeout (float): tiempo máximo de espera para la solicitud.
        Returns:
            - Dict: respuesta JSON del endpoint de Supabase.
        """
        import asyncio

        return asyncio.get_event_loop().run_until_complete(
            self.post_token_refresh(
                refresh_token, prefer_publishable=prefer_publishable, timeout=timeout
            )
        )


def get_supabase_headers(prefer_publishable: bool = True) -> Dict[str, str]:
    """
    Obtiene los headers HTTP necesarios para llamadas a Supabase.
    Paramethers:
        - prefer_publishable (bool): si es True, prefiere la clave publicable/anon.
    Returns:
        - Dict[str, str]: diccionario de headers HTTP.
    """
    request_mngr = SupabaseRequestManager()
    return request_mngr._build_headers(prefer_publishable=prefer_publishable)


__all__ = ["SupabaseRequestManager", "get_supabase_headers"]
