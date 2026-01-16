from functools import lru_cache
import os

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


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

    MASTER_DATABASE_URL: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "MASTER_DATABASE_URL",
            "DOCKER_TEST_MASTER_DATABASE_URL",
        ),
    )

    # Base de Datos por defecto (opcional).
    # Puede construirse desde variables GCLOUD_* en los scripts.

    DATABASE_URL: str | None = None

    # --- Google Cloud SQL (Postgres) ---
    # Cuando está activo, se usará Cloud SQL Python Connector para crear
    # el engine de SQLAlchemy para la DB principal (DATABASE_URL queda como
    # fallback).
    GCLOUD_SQL_USE_CONNECTOR: bool = False
    # Formato: "<PROJECT-ID>:<REGION>:<INSTANCE-NAME>"
    GCLOUD_SQL_INSTANCE_CONNECTION_NAME: str | None = None
    GCLOUD_POSTGRESSQL_INSTANCE_USER: str | None = None
    GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD: str | None = None
    GCLOUD_POSTGRES_DB: str | None = None
    # public | private | psc
    GCLOUD_SQL_IP_TYPE: str = "public"

    # Compat: variables legacy/actuales en .env (mantener mientras migramos)
    # Nota: en tu .env aparece como "..._NAME_CONECTION" (typo), lo soportamos.
    GCLOUD_POSTGRESSQL_INSTANCE_NAME_CONECTION: str | None = None
    GCLOUD_POSTGRESSQL_INSTANCE_PUBLIC_IP: str | None = None
    GCLOUD_POSTGRESSQL_INSTANCE_PORT: int | None = None

    # Fallback / debug (conexión directa por IP/host). No se usa si
    # GCLOUD_SQL_USE_CONNECTOR=True.
    GCLOUD_POSTGRES_HOST: str | None = None
    GCLOUD_POSTGRES_PORT: int = 5432

    # CORS
    CORS_ORIGINS: list[str] = []
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    # Hosts permitidos (para TrustedHostMiddleware)
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]
    # Tenant / Supabase / QR / Vouchers
    TENANT_ORIGINS_JSON: str | None = None
    TENANT_HOST_MAP_JSON: str | None = None
    BASE_DOMAIN: str | None = None
    TENANT_HEADER: str = "X-Tenant-Id"

    # Supabase / Auth (JWKS)
    SUPABASE_URL: str | None = None
    SUPABASE_SERVICE_ROLE_KEY: str | None = None
    SUPABASE_JWKS_URL: str | None = None
    JWKS_CACHE_TTL: int = 300

    # QR settings
    QR_BUCKET: str | None = None
    QR_EXPIRY_DAYS: int = 90
    QR_EXPIRY_NOTICE_DAYS: int = 7
    QR_BUCKET_ACCESS_KEY_ID: str | None = None
    QR_BUCKET_SECRET_ACCESS_KEY: str | None = None
    QR_BUCKET_ENDPOINT: str | None = None

    # Voucher / other buckets
    VOUCHER_BUCKET: str | None = None
    VOUCHER_BUCKET_ACCESS_KEY_ID: str | None = None
    VOUCHER_BUCKET_SECRET_ACCESS_KEY: str | None = None
    VOUCHER_BUCKET_ENDPOINT: str | None = None
    # Configuración Pydantic V2 (Reemplaza a class Config)
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.docker"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


# para que usamos este decorador
@lru_cache
def get_settings() -> Settings:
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
