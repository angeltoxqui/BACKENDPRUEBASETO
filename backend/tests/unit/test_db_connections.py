import os
import pytest


def _is_placeholder(val: str) -> bool:
    if not val:
        return True
    low = val.lower()
    return (
        "your_password" in low or "your_password" in val or val.strip().startswith("<")
    )


@pytest.mark.parametrize("env_var", ["DATABASE_URL", "MASTER_DATABASE_URL"])
def test_db_connection_from_env(env_var):
    """Attempt connection using psycopg2. Skips if env var missing/placeholder or driver absent."""
    # Prefer pydantic settings when available, but fall back to environment variables
    try:
        from app.core.config import get_settings

        settings = get_settings()
    except Exception:
        settings = None

    dsn = os.environ.get(env_var) or (
        getattr(settings, env_var, None) if settings else None
    )
    if not dsn or _is_placeholder(dsn):
        pytest.skip(
            f"{env_var} no configurada o es un placeholder; saltando test de conexión."
        )

    # Allow either psycopg (psycopg3) or psycopg2
    pg_driver = None
    try:
        import psycopg as pg  # type: ignore

        pg_driver = "psycopg"
    except Exception:
        try:
            import psycopg2  # type: ignore

            pg_driver = "psycopg2"
        except Exception:
            pytest.skip(
                "Ningún driver Postgres instalado; instala psycopg[binary] o psycopg2-binary para ejecutar la prueba."
            )

    # Normalize possible SQLAlchemy-style scheme
    if dsn.startswith("postgresql+psycopg://"):
        dsn = dsn.replace("postgresql+psycopg://", "postgresql://")

    try:
        if pg_driver == "psycopg":
            import psycopg as pg  # type: ignore

            conn = pg.connect(dsn)
            conn.close()
        else:
            import psycopg2  # type: ignore

            conn = psycopg2.connect(dsn, connect_timeout=5)
            conn.close()
    except Exception as e:
        pytest.fail(f"No se pudo conectar a {env_var}: {e}")
