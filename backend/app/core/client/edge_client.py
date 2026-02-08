from functools import lru_cache
from supabase import create_client, Client

from ..config import get_settings


@lru_cache()
def get_supabase_client() -> Client:
    """Factory para crear y cachear un cliente de Supabase.

    Usa effective_supabase_url y effective_service_key de Settings
    (prioriza SB_LOCAL_* sobre SUPABASE_* automáticamente).

    Returns:
        Client: cliente de Supabase
    """
    settings = get_settings()
    url: str | None = settings.effective_supabase_url
    key: str | None = settings.effective_service_key

    if not url or not key:
        raise RuntimeError(
            "Supabase client config missing. "
            "Set SB_LOCAL_URL + SB_LOCAL_SECRET_KEY (local) "
            "or SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY (production)."
        )

    return create_client(url, key)


def get_client() -> Client:
    """Get the default Supabase client instance."""
    return get_supabase_client()
