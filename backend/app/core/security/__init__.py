"""Paquete de seguridad central.

Exporta la API pública para que el resto del proyecto importe desde
`app.core.security` (p. ej. `from app.core.security import get_current_user`).
"""

from .jwks import JWKSManager, decode_supabase_token, jwks_manager
from .deps import get_current_user, get_current_superadmin

__all__ = [
    "JWKSManager",
    "jwks_manager",
    "decode_supabase_token",
    "get_current_user",
    "get_current_superadmin",
]
