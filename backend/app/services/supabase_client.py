"""
Este módulo expone un cliente reutilizable de Supabase.
Funcionalidades:
- Carga variables de entorno desde `.env.local` si existe (solo para desarrollo local).
- Crea un cliente Supabase reutilizable si las variables necesarias están presentes.
- Exporta el cliente Supabase o None si no está configurado correctamente.

"""

# Este módulo expone un cliente reutilizable de Supabase.
# Comentarios (español):
# - Para desarrollo local se carga `.env.local` si existe y no sobreescribe
#   variables de entorno ya definidas.
# - Para local se utilizan variables `SB_LOCAL_URL` y `SB_LOCAL_SECRET_KEY`.

import os
from pathlib import Path
from backend.app.core.env_loader import load_env_file
from supabase import create_client, Client
from typing import Optional


# Intentar cargar `.env.local` desde la raíz del repo (útil en entorno local de pruebas)
_env_path = Path(__file__).resolve().parents[3] / ".env.local"
load_env_file(_env_path)

# Escoger URL y KEY con nombres representativos
supabase_url: Optional[str] = os.environ.get("SUPABASE_URL") or os.environ.get(
    "SB_LOCAL_URL"
)
supabase_service_key: Optional[str] = (
    os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or os.environ.get("SB_LOCAL_SECRET_KEY")
)

# Crear cliente solo si están presentes URL y KEY
supabase: Optional[Client]
if supabase_url and supabase_service_key:
    supabase = create_client(supabase_url, supabase_service_key)
    print("Supabase client creado correctamente.")
else:
    supabase = None
    print("Error al crear cliente de SUPABASE: faltan URL o KEY.")
