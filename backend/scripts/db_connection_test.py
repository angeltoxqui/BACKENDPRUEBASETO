from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"


class DBCheckSettings(BaseSettings):
    """Settings mínimos para el chequeo de DB.

    Importante: no dependemos de `app.core.config.Settings` porque ese modelo
    tiene otros campos requeridos (SECRET_KEY, etc.) y este script solo
    necesita `DATABASE_URL`/`MASTER_DATABASE_URL`.
    """

    DATABASE_URL: str | None = None
    MASTER_DATABASE_URL: str | None = None

    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


def _bootstrap_import_path() -> None:
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))


def _normalize_url(url: str) -> str:
    if not url:
        return url
    return url.replace("postgresql+psycopg://", "postgresql://")


def _redact_dsn(dsn: str) -> str:
    if not dsn:
        return dsn
    if "://" in dsn:
        parts = urlsplit(dsn)
        if parts.password is None:
            return dsn
        netloc = parts.hostname or ""
        if parts.username:
            netloc = f"{parts.username}:***@{netloc}"
        if parts.port:
            netloc = f"{netloc}:{parts.port}"
        return urlunsplit(
            (parts.scheme, netloc, parts.path, parts.query, parts.fragment)
        )

    # conninfo estilo libpq: "... password=..."
    return re.sub(r"\bpassword=\S+", "password=***", dsn)


def _classify_by_sqlstate(sqlstate: str | None) -> str:
    if not sqlstate:
        return "error"
    mapping = {
        "28P01": "auth (password inválida)",
        "28000": "auth (rol/credenciales inválidas)",
        "3D000": "db (base de datos no existe)",
        "53300": "db (too many connections)",
        "57P03": "db (cannot connect now)",
        "08001": "network (no se pudo establecer conexión)",
        "08006": "network (connection failure)",
    }
    return mapping.get(sqlstate, f"sqlstate {sqlstate}")


def _is_placeholder(value: str | None) -> bool:
    if not value:
        return True
    low = value.lower()
    return (
        "your_password" in low
        or "your_project_ref" in low
        or "<" in value
        or ">" in value
    )


def connect_dsn(dsn: str, timeout_s: int = 5) -> bool:
    """Intento de conexión a DSN; devuelve True si la conexión funciona.

    Renombrada a `connect_dsn` para evitar que pytest la recoja como test
    (fixture 'dsn' ausente)."""
    dsn = _normalize_url(dsn)
    pretty = _redact_dsn(dsn)

    # Prefer psycopg3 (psycopg[binary]) y luego psycopg2.
    try:
        import psycopg
        from psycopg import Error as PsycopgError

        try:
            with psycopg.connect(dsn, connect_timeout=timeout_s) as conn:
                conn.execute("SELECT 1")
            print(f"OK: {pretty}")
            return True
        except PsycopgError as exc:
            sqlstate = getattr(exc, "sqlstate", None)
            diag = getattr(exc, "diag", None)
            category = _classify_by_sqlstate(sqlstate)
            detail = str(exc)
            if diag is not None and getattr(diag, "message_primary", None):
                detail = str(diag.message_primary)
            print(f"FAIL: {pretty} -> {category}: {detail}")
            return False
    except Exception:
        pass

    try:
        import psycopg2

        try:
            conn = psycopg2.connect(dsn, connect_timeout=timeout_s)
            try:
                cur = conn.cursor()
                cur.execute("SELECT 1")
                cur.close()
            finally:
                conn.close()
            print(f"OK: {pretty}")
            return True
        except Exception as exc:
            sqlstate = getattr(exc, "pgcode", None)
            category = _classify_by_sqlstate(sqlstate)
            print(f"FAIL: {pretty} -> {category}: {exc}")
            return False
    except Exception as exc:
        print(
            "FAIL: "
            f"{pretty} -> driver: no hay psycopg ni psycopg2 disponibles "
            f"({exc})"
        )
        return False


def main() -> int:
    _bootstrap_import_path()

    # Cargar .env en os.environ si python-dotenv está disponible, de modo
    # que las variables GCLOUD_* queden accesibles vía os.environ.
    try:
        from dotenv import load_dotenv  # type: ignore

        env_path = REPO_ROOT / ".env"
        if env_path.exists():
            load_dotenv(dotenv_path=str(env_path))
    except Exception:
        # dotenv no disponible — continuamos aunque las vars deberán venir
        # desde el entorno real.
        pass

    try:
        settings = DBCheckSettings()
    except Exception as exc:
        print("FAIL: no se pudo cargar .env para DB-check")
        print(exc)
        return 2

    # Orden: env real del proceso tiene prioridad sobre .env
    raw_env_db = os.environ.get("DATABASE_URL")
    settings_db = getattr(settings, "DATABASE_URL", None)
    # Preferir valor no vacío desde el proceso, sino el de settings
    database_url = (
        raw_env_db
        if raw_env_db is not None and raw_env_db.strip() != ""
        else settings_db
    )
    # Nota: ya no comprobamos MASTER_DATABASE_URL aquí — la conexión se
    # valida usando la URL construida desde variables GCLOUD_* o
    # desde `DATABASE_URL` si está presente.

    # Construir DATABASE_URL preferentemente desde variables GCLOUD.
    g_user = getattr(
        settings, "GCLOUD_POSTGRESSQL_INSTANCE_USER", None
    ) or os.environ.get("GCLOUD_POSTGRESSQL_INSTANCE_USER")
    g_pass = getattr(
        settings, "GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD", None
    ) or os.environ.get("GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD")
    g_host = (
        getattr(settings, "GCLOUD_POSTGRESSQL_INSTANCE_PUBLIC_IP", None)
        or os.environ.get("GCLOUD_POSTGRESSQL_INSTANCE_PUBLIC_IP")
        or getattr(settings, "GCLOUD_POSTGRESSQL_INSTANCE_OUT_IP", None)
    )
    g_port = (
        getattr(settings, "GCLOUD_POSTGRESSQL_INSTANCE_PORT", None)
        or os.environ.get("GCLOUD_POSTGRESSQL_INSTANCE_PORT")
        or "5432"
    )
    g_db = getattr(settings, "GCLOUD_POSTGRES_DB", None) or os.environ.get(
        "GCLOUD_POSTGRES_DB"
    )

    if g_user and g_pass and g_host and g_db:
        # Construir siempre desde GCLOUD vars cuando estén disponibles.
        u = quote_plus(str(g_user))
        p = quote_plus(str(g_pass))
        database_url = f"postgresql://{u}:{p}@{g_host}:{g_port}/{g_db}"
        print("DATABASE_URL construido desde variables GCLOUD (redactado):")
        print(_redact_dsn(database_url))
    else:
        # Fallback: usar DATABASE_URL del env o del settings
        raw_env_db = os.environ.get("DATABASE_URL")
        settings_db = getattr(settings, "DATABASE_URL", None)
        database_url = (
            raw_env_db
            if raw_env_db is not None and raw_env_db.strip() != ""
            else settings_db
        )

    ok = True
    if _is_placeholder(database_url):
        print("MISSING: DATABASE_URL")
        ok = False
    else:
        assert database_url is not None
        ok = connect_dsn(database_url) and ok

    # Ya no se valida MASTER_DATABASE_URL en este script.

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
