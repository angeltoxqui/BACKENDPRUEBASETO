import os
import pytest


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
    return False


@pytest.mark.parametrize("env_var", ["DATABASE_URL", "MASTER_DATABASE_URL"])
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
