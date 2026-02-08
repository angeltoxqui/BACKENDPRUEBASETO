from functools import lru_cache
import os

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración central del backend SETOI.

    Carga variables desde .env (o .env.local para Supabase local).
    """

    PROJECT_NAME: str = "SETOI"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api"

    # --- Seguridad (JWT legacy para QR flow) ---
    SECRET_KEY: str = "change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # SuperAdmin (credenciales globales desde .env)
    SUPER_ADMIN_USER: str | None = None
    SUPER_ADMIN_PASSWORD: str | None = None

    # --- CORS / Hosts / Tenants ---
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

    TENANT_ORIGINS_JSON: str | None = None
    TENANT_HOST_MAP_JSON: str | None = None
    BASE_DOMAIN: str | None = None
    TENANT_HEADER: str = "X-Tenant-Id"

    # --- Supabase (producción) ---
    SUPABASE_URL: str | None = None
    SUPABASE_ANON_KEY: str | None = None
    SUPABASE_SERVICE_ROLE_KEY: str | None = None
    SUPABASE_JWKS_URL: str | None = None
    JWKS_CACHE_TTL: int = 300

    # --- Supabase Local (desarrollo) ---
    # Estos sobreescriben SUPABASE_URL/keys cuando están presentes.
    # Se cargan desde .env.local automáticamente.
    SB_LOCAL_URL: str | None = None
    SB_LOCAL_URL_DB: str | None = None
    SB_LOCAL_PUBLISHABLE_KEY: str | None = None
    SB_LOCAL_SECRET_KEY: str | None = None
    SB_LOCAL_ANON_KEY: str | None = None

    # --- QR / Storage ---
    QR_BUCKET: str | None = None
    QR_EXPIRY_DAYS: int = 90
    QR_EXPIRY_NOTICE_DAYS: int = 7
    QR_BUCKET_ACCESS_KEY_ID: str | None = None
    QR_BUCKET_SECRET_ACCESS_KEY: str | None = None
    QR_BUCKET_ENDPOINT: str | None = None

    VOUCHER_BUCKET: str | None = None
    VOUCHER_BUCKET_ACCESS_KEY_ID: str | None = None
    VOUCHER_BUCKET_SECRET_ACCESS_KEY: str | None = None
    VOUCHER_BUCKET_ENDPOINT: str | None = None

    # --- JWT propio (QR flow) ---
    JWT_SECRET: str | None = None
    JWT_EXP_HOURS: int = 8

    # --- DEPRECATED: Database / GCloud (mantener por compatibilidad, no usar) ---
    MASTER_DATABASE_URL: str | None = Field(default=None, deprecated=True)
    DATABASE_URL: str | None = Field(default=None, deprecated=True)
    GCLOUD_SQL_USE_CONNECTOR: bool = False
    GCLOUD_SQL_INSTANCE_CONNECTION_NAME: str | None = None
    GCLOUD_POSTGRESSQL_INSTANCE_USER: str | None = None
    GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD: str | None = None
    GCLOUD_POSTGRES_DB: str | None = None
    GCLOUD_SQL_IP_TYPE: str = "public"
    GCLOUD_POSTGRESSQL_INSTANCE_NAME_CONECTION: str | None = None
    GCLOUD_POSTGRESSQL_INSTANCE_PUBLIC_IP: str | None = None
    GCLOUD_POSTGRESSQL_INSTANCE_PORT: int | None = None
    GCLOUD_POSTGRES_HOST: str | None = None
    GCLOUD_POSTGRES_PORT: int = 5432

    model_config = SettingsConfigDict(
        env_file=(".env.local", ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def effective_supabase_url(self) -> str | None:
        """URL efectiva de Supabase: SB_LOCAL_URL si existe, sino SUPABASE_URL."""
        return self.SB_LOCAL_URL or self.SUPABASE_URL

    @property
    def effective_service_key(self) -> str | None:
        """Service key efectiva: SB_LOCAL_SECRET_KEY si existe, sino SUPABASE_SERVICE_ROLE_KEY."""
        return self.SB_LOCAL_SECRET_KEY or self.SUPABASE_SERVICE_ROLE_KEY

    @property
    def effective_anon_key(self) -> str | None:
        """Anon key efectiva: SB_LOCAL_ANON_KEY si existe, sino SUPABASE_ANON_KEY."""
        return self.SB_LOCAL_ANON_KEY or self.SUPABASE_ANON_KEY

    @property
    def effective_jwks_url(self) -> str | None:
        """JWKS URL efectiva: construye desde SB_LOCAL_URL si existe, sino SUPABASE_JWKS_URL."""
        if self.SB_LOCAL_URL:
            return f"{self.SB_LOCAL_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"
        return self.SUPABASE_JWKS_URL


# para que usamos este decorador
@lru_cache
def get_settings() -> Settings:
    """Obtiene la configuración del backend, cacheada.

    Carga automáticamente .env.local (prioridad) y .env.
    Acepta override via variable SETTINGS_ENV_FILE.
    """
    env_file = os.environ.get("SETTINGS_ENV_FILE")
    if env_file and env_file.strip():
        return Settings(_env_file=env_file.strip())  # type: ignore[call-arg]
    return Settings()  # type: ignore[call-arg]


def get_present_settings() -> dict:
    """Devuelve un diccionario con solo las variables de entorno
    que están presentes (valores != None). Útil para mostrar o
    inspeccionar qué valores vinieron realmente del entorno o
    del archivo `.env`.

    Uso:
        from app.core.config import get_present_settings
        print(get_present_settings())
    """
    settings = get_settings()
    return settings.model_dump(exclude_none=True)


# probar:
# python -c "from app.core.config import get_settings; print(get_settings())"
