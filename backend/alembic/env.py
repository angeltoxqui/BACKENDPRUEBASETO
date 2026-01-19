import os
import re
import sys
from logging.config import fileConfig

from alembic import context  # type: ignore[attr-defined]
from sqlalchemy import engine_from_config, pool, text

# make app importable
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, project_root)
# also ensure backend folder is on path (project layout: backend/ is python package root)
backend_path = os.path.join(project_root, "backend")
if os.path.isdir(backend_path):
    sys.path.insert(0, backend_path)

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import the metadata from the project's models
target_metadata = None
try:
    # try importing using the package name used in the app
    from app.models.base import Base

    target_metadata = Base.metadata
except Exception:
    target_metadata = None

# Override sqlalchemy.url with env var if present
db_url = (
    os.getenv("MASTER_DATABASE_URL")
    or os.getenv("DATABASE_URL")
    or "sqlite:///./master.db"
)
config.set_main_option("sqlalchemy.url", db_url)


_TENANT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _get_tenant_schema() -> str | None:
    args = context.get_x_argument(as_dictionary=True)
    tenant = args.get("tenant") if args else None
    if not tenant:
        tenant = os.getenv("ALEMBIC_TENANT_SCHEMA")
    if not tenant:
        return None
    tenant = tenant.strip()
    if not tenant:
        return None
    if not _TENANT_RE.match(tenant):
        raise ValueError(
            "Invalid tenant schema name. " "Use alphanumeric + underscore only."
        )
    return tenant


def _set_search_path(connection, tenant_schema: str) -> None:
    connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{tenant_schema}"'))
    connection.execute(text(f'SET search_path TO "{tenant_schema}",public'))
    connection.commit()
    connection.dialect.default_schema_name = tenant_schema


def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")
    tenant_schema = _get_tenant_schema()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema=tenant_schema,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    tenant_schema = _get_tenant_schema()

    with connectable.connect() as connection:
        if tenant_schema and connection.dialect.name == "postgresql":
            _set_search_path(connection, tenant_schema)

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=tenant_schema,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
