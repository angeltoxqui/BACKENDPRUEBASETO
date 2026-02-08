"""
Manager para llamadas HTTP a endpoints de Supabase que requieren
manejo especial de headers y tokens.
"""

from typing import Dict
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
        Usa effective_* properties de Settings (prioriza SB_LOCAL_* automatically).
        """

        def _valid_key(v: object) -> bool:
            return isinstance(v, str) and v.strip() != ""

        if prefer_publishable:
            # Prefer explicit local publishable key
            pub = getattr(self.settings, "SB_LOCAL_PUBLISHABLE_KEY", None)
            if _valid_key(pub):
                return pub
            # Prefer explicit anon/publishable keys if provided in settings
            anon_local = getattr(self.settings, "SB_LOCAL_ANON_KEY", None)
            if _valid_key(anon_local):
                return anon_local
            pub = getattr(self.settings, "SUPABASE_PUBLISHABLE_KEY", None)
            if _valid_key(pub):
                return pub
            anon = getattr(self.settings, "SUPABASE_ANON_KEY", None)
            if _valid_key(anon):
                return anon

        # anon fallback using computed property
        anon = getattr(self.settings, "effective_anon_key", None)
        if _valid_key(anon):
            return anon

        # last resort: explicit service role key first
        svc = getattr(self.settings, "SUPABASE_SERVICE_ROLE_KEY", None)
        if _valid_key(svc):
            return svc
        # then computed property as fallback
        svc_eff = getattr(self.settings, "effective_service_key", None)
        if _valid_key(svc_eff):
            return svc_eff

        raise RuntimeError("No Supabase API key available (anon/publishable/service).")

    # Public wrapper to select an API key (preferred over calling the private method)
    def select_apikey(self, prefer_publishable: bool = True) -> str:
        """
        Selecciona la API key adecuada según el contexto.
        Parameters:
            - prefer_publishable (bool): si es True, prefiere la clave publicable/anon.
        Returns:
            - str: la clave API seleccionada.
        """
        return self._select_apikey(prefer_publishable=prefer_publishable)

    # Test compatibility wrappers - reuse existing logic
    def get_public_api_key(self) -> str:
        """
        Obtiene la clave API pública/anon. Reutiliza select_apikey().
        Returns:
            - str: la clave API pública.
        """
        return self.select_apikey(prefer_publishable=True)

    def get_service_api_key(self) -> str:
        """
        Obtiene la clave API de servicio. Reutiliza select_apikey().
        Returns:
            - str: la clave API de servicio.
        """
        return self.select_apikey(prefer_publishable=False)

    def build_headers(
        self,
        api_key: str,
        authorization: str = None,
        additional_headers: Dict[str, str] = None,
    ) -> Dict[str, str]:
        """
        Construye headers HTTP con API key y headers adicionales.
        Compatible con tests existentes.
        Parameters:
            - api_key (str): la API key a usar
            - authorization (str, optional): header Authorization
            - additional_headers (Dict[str, str], optional): headers adicionales
        Returns:
            - Dict[str, str]: headers HTTP construidos
        """
        headers = {"Content-Type": "application/json", "apikey": api_key}
        if authorization:
            headers["Authorization"] = authorization
        if additional_headers:
            headers.update(additional_headers)
        return headers

    def get_supabase_url(self) -> str:
        """
        Obtiene la URL de Supabase configurada. Reutiliza get_settings().
        Returns:
            - str: URL de Supabase
        """
        return self.settings.SUPABASE_URL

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


def get_service_auth_headers(
    additional_headers: Dict[str, str] = None,
) -> Dict[str, str]:
    """
    Obtiene headers de autorización usando la Service Role Key de Supabase.
    Parameters:
        - additional_headers (Dict[str, str], optional): headers adicionales a incluir.
    Returns:
        - Dict[str, str]: diccionario de headers HTTP con Authorization.
    """
    request_mngr = SupabaseRequestManager()
    key = request_mngr.get_service_api_key()
    headers = request_mngr.build_headers(key, additional_headers=additional_headers)
    # Ensure Authorization header is always present for service-level calls
    headers["Authorization"] = f"Bearer {key}"
    return headers


__all__ = ["SupabaseRequestManager", "get_supabase_headers"]
