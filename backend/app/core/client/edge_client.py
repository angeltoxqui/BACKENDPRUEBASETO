from functools import lru_cache
import os
from supabase import create_client, Client

from ..config import get_settings


@lru_cache()
def get_supabase_client() -> Client:
    """Factory para crear y cachear un cliente de Supabase.
        Usa get_settings() para obtener la configuración desde variables de entorno
    o el archivo .env.
        Returns:
        Client: cliente de Supabase
    """
    settings = get_settings()
    url: str | None = os.environ.get("SB_LOCAL_URL") or settings.SUPABASE_URL
    key: str | None = (
        os.environ.get("SB_LOCAL_SECRET_KEY") or settings.SUPABASE_SERVICE_ROLE_KEY
    )

    if not url or not key:
        raise RuntimeError(
            "Supabase client config missing (SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY)"
        )

    return create_client(url, key)


# Backwards-compatible module-level client getter
def get_client() -> Client:
    """Get the default Supabase client instance."""
    return get_supabase_client()
