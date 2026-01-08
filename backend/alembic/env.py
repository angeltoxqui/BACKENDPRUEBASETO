import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config
from sqlalchemy import pool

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
fileConfig(config.config_file_name)

# Import the metadata from the project's models
target_metadata = None
try:
    # try importing using the package name used in the app
    from app.models.base import Base

    target_metadata = Base.metadata
except Exception:
    try:
        # fallback: import using explicit backend package path
        from backend.app.models.base import Base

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


def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
