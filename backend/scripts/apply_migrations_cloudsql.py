from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote_plus, urlsplit, urlunsplit

from sqlalchemy import create_engine, text


REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"

_TENANT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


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
    return dsn


def _is_placeholder(value: str | None) -> bool:
    if not value:
        return True
    low = value.lower()
    return (
        "your_password" in low
        or "your_project_ref" in low
        or "your_project" in low
        or "<" in value
        or ">" in value
    )


def _validate_tenant_schema(tenant_schema: str) -> str:
    tenant_schema = tenant_schema.strip()
    if not tenant_schema or not _TENANT_RE.match(tenant_schema):
        raise ValueError(
            "Invalid tenant schema name. Use alphanumeric + underscore only."
        )
    return tenant_schema


def _load_env_if_available() -> None:
    try:
        from dotenv import load_dotenv  # type: ignore

        env_path = REPO_ROOT / ".env"
        if env_path.exists():
            load_dotenv(dotenv_path=str(env_path))
    except Exception:
        pass


def _build_master_url_from_gcloud() -> str | None:
    # Prefer explicit env first
    g_user = os.environ.get("GCLOUD_POSTGRESSQL_INSTANCE_USER")
    g_pass = os.environ.get("GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD")
    g_host = os.environ.get("GCLOUD_POSTGRESSQL_INSTANCE_PUBLIC_IP") or os.environ.get(
        "GCLOUD_POSTGRESSQL_INSTANCE_OUT_IP"
    )
    g_port = os.environ.get("GCLOUD_POSTGRESSQL_INSTANCE_PORT") or "5432"
    g_db = os.environ.get("GCLOUD_POSTGRES_DB")

    if g_user and g_pass and g_host and g_db:
        u = quote_plus(str(g_user))
        p = quote_plus(str(g_pass))
        return f"postgresql://{u}:{p}@{g_host}:{g_port}/{g_db}"
    return None


def _get_master_url() -> str:
    master_url = os.environ.get("MASTER_DATABASE_URL")
    if master_url:
        master_url = _normalize_url(master_url)
        if not _is_placeholder(master_url):
            return master_url

    # Fallback to DATABASE_URL if set and not placeholder
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        db_url = _normalize_url(db_url)
        if not _is_placeholder(db_url):
            return db_url

    # Otherwise attempt to build from GCLOUD vars
    built = _build_master_url_from_gcloud()
    if built:
        return built

    raise RuntimeError(
        "Missing MASTER_DATABASE_URL/DATABASE_URL and GCLOUD vars to build it."
    )


def _make_alembic_config(tenant_schema: str | None):
    from alembic.config import Config

    cfg = Config(str(ALEMBIC_INI))
    x_args = []
    if tenant_schema:
        x_args = [f"tenant={tenant_schema}"]
    cfg.cmd_opts = SimpleNamespace(x=x_args)  # type: ignore[attr-defined]
    return cfg


def _run_upgrade(tenant_schema: str | None) -> None:
    from alembic import command

    cfg = _make_alembic_config(tenant_schema)
    command.upgrade(cfg, "head")


def _fetch_tenants(engine) -> list[str]:
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT schema_name FROM public.tenants ORDER BY tenant_id")
        )
        rows = result.fetchall()
    return [str(row[0]) for row in rows if row and row[0]]


def _read_tenant_revision(engine, tenant_schema: str) -> str:
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text(f"SELECT version_num FROM {tenant_schema}.alembic_version")
            ).fetchone()
            if row and row[0]:
                return str(row[0])
    except Exception:
        return "unknown"
    return "unknown"


def _record_migration(engine, tenant_schema: str, revision: str) -> None:
    applied_by = os.environ.get("MIGRATION_ACTOR", "alembic_script")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO public.schema_migration_history "
                    "(schema_name, migration_name, applied_by) "
                    "VALUES (:schema, :revision, :applied_by) "
                    "ON CONFLICT (schema_name, migration_name) DO NOTHING"
                ),
                {
                    "schema": tenant_schema,
                    "revision": revision,
                    "applied_by": applied_by,
                },
            )
    except Exception:
        return


def main() -> int:
    """Apply Alembic migrations to public and to each tenant schema using Cloud SQL DSN.

    The script will try in order:
    - `MASTER_DATABASE_URL` (if present and not placeholder)
    - `DATABASE_URL` (if present and not placeholder)
    - Build DSN from GCLOUD_* environment variables
    """
    _bootstrap_import_path()
    _load_env_if_available()

    if not ALEMBIC_INI.exists():
        print(f"FAIL: alembic.ini no encontrado: {ALEMBIC_INI}")
        return 1

    try:
        master_url = _get_master_url()
    except Exception as exc:
        print(f"FAIL: {exc}")
        return 1

    os.environ["MASTER_DATABASE_URL"] = master_url
    os.environ["DATABASE_URL"] = master_url

    print("Usando MASTER_DATABASE_URL:")
    print(_redact_dsn(master_url))

    engine = create_engine(master_url)

    print("\n1) Migrando schema public...")
    _run_upgrade(None)

    print("\n2) Migrando schemas tenant...")
    try:
        tenants = _fetch_tenants(engine)
    except Exception as exc:
        print(f"FAIL: no se pudieron listar tenants: {exc}")
        return 1

    for tenant_schema in tenants:
        try:
            tenant_schema = _validate_tenant_schema(tenant_schema)
        except Exception as exc:
            print(f"SKIP: tenant inválido '{tenant_schema}': {exc}")
            continue

        print(f"- Migrando {tenant_schema}...")
        _run_upgrade(tenant_schema)
        revision = _read_tenant_revision(engine, tenant_schema)
        _record_migration(engine, tenant_schema, revision)
        print(f"  OK: revision={revision}")

    print("\nDONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
