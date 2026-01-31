from functools import lru_cache
from pathlib import Path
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
    SUPABASE_ANON_KEY: str | None = None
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
        env_file=(".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


# para que usamos este decorador
@lru_cache
def get_settings() -> Settings:
    env_file = os.environ.get("SETTINGS_ENV_FILE")
    # Si existe un archivo .env.docker en el repo, intentar leer la DSN de
    # pruebas y exponerla como variable de entorno para que pydantic la cargue.
    try:
        env_path_default = Path(__file__).resolve().parents[3] / ".env.docker"
        if env_path_default.exists():
            with env_path_default.open() as ef:
                for line in ef:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.startswith("DOCKER_TEST_MASTER_DATABASE_URL"):
                        parts = line.split("=", 1)
                        if len(parts) == 2:
                            v = parts[1].strip()
                            if v.startswith('"') and v.endswith('"'):
                                v = v[1:-1]
                            # sólo establecer si no está en el entorno
                            os.environ.setdefault("DOCKER_TEST_MASTER_DATABASE_URL", v)
    except Exception:
        pass
    # Si en entorno está presente la variable URL de pruebas en Docker, forzamos
    # que `MASTER_DATABASE_URL` apunte a ella para evitar que `.env` con valores
    # de producción (placeholder) los sobreescriba durante tests locales.
    docker_dsn = os.environ.get("DOCKER_TEST_MASTER_DATABASE_URL")
    if docker_dsn:
        os.environ["MASTER_DATABASE_URL"] = docker_dsn

    if env_file and env_file.strip():
        return Settings(_env_file=env_file.strip())  # type: ignore[call-arg]
    settings = Settings()  # type: ignore[call-arg]

    # Si el MASTER_DATABASE_URL cargado parece un placeholder (p.ej. apunta
    # a supabase con YOUR_PROJECT_REF) y existe un `.env.docker` en el repo,
    # intentar leer `DOCKER_TEST_MASTER_DATABASE_URL` desde ese archivo y
    # reconstruir Settings para usar la DSN local de pruebas.
    master = getattr(settings, "MASTER_DATABASE_URL", None)
    if master and "YOUR_PROJECT_REF" in master:
        env_path = Path(__file__).resolve().parents[3] / ".env.docker"
        if env_path.exists():
            try:
                with env_path.open() as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        if line.startswith("DOCKER_TEST_MASTER_DATABASE_URL"):
                            # parse KEY=VALUE (allow quotes)
                            parts = line.split("=", 1)
                            if len(parts) == 2:
                                v = parts[1].strip()
                                if v.startswith('"') and v.endswith('"'):
                                    v = v[1:-1]
                                os.environ["MASTER_DATABASE_URL"] = v
                                # reconstruir settings para recoger la nueva DSN
                                return Settings()  # type: ignore[call-arg]
            except Exception:
                pass

    # If the settings loaded a usable MASTER_DATABASE_URL from `.env` (or via
    # alias DOCKER_TEST_MASTER_DATABASE_URL) and the explicit environment
    # variable `DOCKER_TEST_MASTER_DATABASE_URL` is not set, export it so
    # tests that read `os.environ` (like `test_tenancy._read_docker_test_master_dsn`)
    # can find the DSN during pytest runs.
    try:
        docker_env = os.environ.get("DOCKER_TEST_MASTER_DATABASE_URL")
        if not docker_env:
            master_val = getattr(settings, "MASTER_DATABASE_URL", None)
            if master_val and "YOUR_PROJECT_REF" not in master_val:
                # Heuristic: if MASTER_DATABASE_URL looks like a DSN, export it.
                if master_val.startswith("postgresql") or master_val.startswith(
                    "postgresql+"
                ):
                    os.environ.setdefault("DOCKER_TEST_MASTER_DATABASE_URL", master_val)
    except Exception:
        # Be conservative: never fail settings construction due to env export.
        pass

    return settings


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
