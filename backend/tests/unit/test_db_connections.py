import os
import pytest
from urllib.parse import quote_plus


def _is_placeholder(val: str) -> bool:
    if not val:
        return True
    low = val.lower()
    placeholder_tokens = (
        "your_password",
        "your_project_ref",
        "your_project",
        "yourproject",
    )
    if any(tok in low for tok in placeholder_tokens):
        return True
    if val.strip().startswith("<"):
        return True
    if "${{" in val:
        return True
    return False


def _build_railway_public_url() -> str | None:
    user = os.environ.get("PGUSER") or os.environ.get("POSTGRES_USER")
    password = os.environ.get("PGPASSWORD") or os.environ.get("POSTGRES_PASSWORD")
    host = os.environ.get("RAILWAY_TCP_PROXY_DOMAIN")
    port = os.environ.get("RAILWAY_TCP_PROXY_PORT")
    db = os.environ.get("PGDATABASE") or os.environ.get("POSTGRES_DB")
    if not all([user, password, host, port, db]):
        return None
    # URL-encode the password to ensure special characters don't break the DSN
    password_quoted = quote_plus(password)
    return f"postgresql://{user}:{password_quoted}@{host}:{port}/{db}"


@pytest.mark.parametrize("env_var", ["DATABASE_PUBLIC_URL", "MASTER_DATABASE_URL"])
def test_db_connection_from_env(env_var):
    """Intentar conexión real a Postgres.

    Se salta si la variable no existe/placeholder o si no hay driver.
    """
    # Prefer pydantic settings when available, but fall back to env vars.
    try:
        from app.core.config import get_settings

        settings = get_settings()
    except Exception:
        settings = None

    dsn = os.environ.get(env_var) or (
        getattr(settings, env_var, None) if settings else None
    )

    if env_var == "DATABASE_PUBLIC_URL":
        if not dsn or "${{" in dsn:
            dsn = _build_railway_public_url()
        if not dsn or _is_placeholder(dsn):
            pytest.fail(
                "DATABASE_PUBLIC_URL no resolvible. Configura PGUSER/PGPASSWORD/"
                "RAILWAY_TCP_PROXY_DOMAIN/RAILWAY_TCP_PROXY_PORT/PGDATABASE."
            )

    if not dsn or _is_placeholder(dsn):
        pytest.skip(f"{env_var} no configurada o es un placeholder; saltando test.")

    # En el entorno de tests usamos SQLite; este test solo aplica a Postgres.
    low = dsn.lower()
    if low.startswith("sqlite"):
        pytest.skip(f"{env_var} apunta a SQLite; saltando test Postgres.")
    if not (
        low.startswith("postgresql://")
        or low.startswith("postgres://")
        or low.startswith("postgresql+")
    ):
        pytest.skip(f"{env_var} no parece Postgres; saltando test Postgres.")

    # Allow either psycopg (psycopg3) or psycopg2
    pg_driver: str | None = None
    pg_mod = None
    psycopg2_mod = None
    try:
        import psycopg as pg  # type: ignore

        pg_driver = "psycopg"
        pg_mod = pg
    except Exception:
        try:
            import psycopg2  # type: ignore

            pg_driver = "psycopg2"
            psycopg2_mod = psycopg2
        except Exception:
            pytest.skip(
                "Ningún driver Postgres instalado; instala psycopg[binary] "
                "o psycopg2-binary para ejecutar la prueba."
            )

    # Normalize possible SQLAlchemy-style scheme
    if dsn.startswith("postgresql+psycopg://"):
        dsn = dsn.replace("postgresql+psycopg://", "postgresql://")

    try:
        if pg_driver == "psycopg":
            assert pg_mod is not None
            conn = pg_mod.connect(dsn)
            conn.close()
        else:
            assert psycopg2_mod is not None
            conn = psycopg2_mod.connect(dsn, connect_timeout=5)
            conn.close()
    except Exception as e:
        pytest.fail(f"No se pudo conectar a {env_var}: {e}")
