from functools import lru_cache
from typing import List
from typing import Optional

from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):
    """
    Esta clase o modelo se encarga de generar
    una configuracion inicial
    """

    PROJECT_NAME: str | None = None
    VERSION: str | None = None
    API_V1_STR: str | None = None

    # Seguridad
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int | None = None

    # SuperAdmin (credenciales globales desde .env)
    SUPER_ADMIN_USER: str | None = None
    SUPER_ADMIN_PASSWORD: str | None = None

    # Base de Datos Master (para superadmins y tenants)
    MASTER_DATABASE_URL: str = "sqlite:///./master.db"

    # Base de Datos por defecto (legacy, usado por tenants si no se especifica)
    DATABASE_URL: str

    # CORS
    CORS_ORIGINS: list[str] = []
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    # Hosts permitidos (para TrustedHostMiddleware)
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]
    # Configuración Pydantic V2 (Reemplaza a class Config)
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=True, extra="ignore"
    )


# para que usamos este decorador
@lru_cache
def get_settings() -> Settings:
    return Settings()


# probar: python -c "from app.core.config import get_settings; print(get_settings().DATABASE_URL)"
