import os
from pathlib import Path

import pytest
import logging
from app.core.config import get_settings
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker


def _read_docker_test_master_dsn() -> str | None:
    env_dsn = os.environ.get("DOCKER_TEST_MASTER_DATABASE_URL")
    if env_dsn:
        return env_dsn

    env_path = Path(__file__).resolve().parents[2] / ".env.docker"
    if not env_path.exists():
        return None

    try:
        with env_path.open() as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("DOCKER_TEST_MASTER_DATABASE_URL"):
                    parts = line.split("=", 1)
                    if len(parts) == 2:
                        v = parts[1].strip()
                        if v.startswith('"') and v.endswith('"'):
                            v = v[1:-1]
                        return v
    except Exception:
        return None

    return None


@pytest.mark.integration
def test_create_new_tenant_schema():
    """
    Prueba crítica: Verifica que podemos crear un nuevo tenant
    y que hereda las tablas y FKs correctamente.
    """
    settings = get_settings()
    master_dsn = settings.MASTER_DATABASE_URL
    if master_dsn and "YOUR_PROJECT_REF" in master_dsn:
        master_dsn = _read_docker_test_master_dsn()

    if not master_dsn:
        raise RuntimeError(
            "MASTER_DATABASE_URL is required for integration tests. "
            "Provide DOCKER_TEST_MASTER_DATABASE_URL in .env.docker "
            "or set MASTER_DATABASE_URL."
        )

    # Mostrar qué DSN se está usando para diagnosticar fallos de conexión
    logging.getLogger(__name__).info(
        "MASTER_DATABASE_URL for integration test: %s", master_dsn
    )

    # Añadir `connect_timeout` para evitar esperas largas en intentos de conexión
    engine = create_engine(master_dsn, connect_args={"connect_timeout": 5})
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    new_tenant = "tenant_prueba_pytest"

    with TestingSessionLocal() as db:
        try:
            # 1. Limpieza previa (por si corriste el test antes)
            db.execute(text(f"DROP SCHEMA IF EXISTS {new_tenant} CASCADE;"))
            db.commit()

            # 2. EJECUTAR TU FUNCIÓN (La magia del SP)
            # Esto llama a public.create_tenant_schema('tenant_prueba_pytest')
            db.execute(
                text("SELECT public.create_tenant_schema(:schema);"),
                {"schema": new_tenant},
            )
            db.commit()

            # 3. Validaciones

            # A. ¿Existe el schema?
            schema_exists = db.execute(
                text(
                    "SELECT schema_name FROM information_schema.schemata "
                    "WHERE schema_name = :schema"
                ),
                {"schema": new_tenant},
            ).scalar()
            assert schema_exists == new_tenant

            # B. ¿Se copiaron las tablas? (ej. 'productos')
            table_exists = db.execute(
                text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = :schema AND table_name = 'productos'"
                ),
                {"schema": new_tenant},
            ).scalar()
            assert table_exists == "productos"

            # C. ¿Se copiaron las Foreign Keys correctamente?
            # Verificamos que 'orden_items' apunte a 'ordenes'
            # DEL NUEVO SCHEMA, no del template.
            fk_check = db.execute(
                text(
                    "SELECT ccu.table_schema "
                    "FROM information_schema.table_constraints AS tc "
                    "JOIN information_schema.constraint_column_usage AS ccu "
                    "  ON ccu.constraint_name = tc.constraint_name "
                    "  AND ccu.constraint_schema = tc.constraint_schema "
                    "WHERE tc.constraint_type = 'FOREIGN KEY' "
                    "  AND tc.table_schema = :schema "
                    "  AND tc.table_name = 'orden_items' "
                    "LIMIT 1"
                ),
                {"schema": new_tenant},
            ).scalar()

            # Si clone_foreign_keys funciona, debe ser el nuevo tenant
            assert fk_check == new_tenant

        finally:
            # Limpieza final (opcional, útil para debug ver qué pasó)
            # db.execute(text(f"DROP SCHEMA IF EXISTS {new_tenant} CASCADE;"))
            # db.commit()
            pass
