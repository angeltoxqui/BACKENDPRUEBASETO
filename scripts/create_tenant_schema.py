#!/usr/bin/env python3
"""
Crear schema tenant e instalar el DDL base para cada tenant.

Descripción (comentario senior):
- Propósito: script idempotente para crear un schema tenant (p.ej. tenant_000001),
    aplicar el DDL mínimo del tenant y registrar la entrada en `public.tenants`.
- Seguridad: este script puede modificar schemas y datos; correrlo en entornos
    de producción sin revisión es peligroso. Ejecutar primero en staging/local.
- Diseño:
    * Valida y normaliza el `tenant_id` a `tenant_######`.
    * Usa `SET search_path TO <schema>,public` para aplicar el DDL dentro del schema.
    * No habilita/gestiona políticas RLS aquí: las políticas deben aplicarse
        separadamente mediante plantillas o migraciones revisadas.
    * Para evitar inyección al construir sentencias dinámicas se usan las utilidades
        de `psycopg.sql` (p. ej. `Identifier`) para nombres de objetos. El DDL
        (bundle multi-statement) se envía como cadena porque es común contener
        múltiples sentencias y comentarios; se usa `# type: ignore[arg-type]` para
        suprimir advertencias estáticas sobre el contenido dinámico.

Uso:
    python scripts/create_tenant_schema.py --tenant-id 1 --name "Demo" --db-url <DB_URL>

Variables de entorno (orden de preferencia):
    1. `--db-url` (argumento CLI)
    2. `PRIMARY_DATABASE_URL`
    3. `MASTER_DATABASE_URL` (retrocompatibilidad)
    4. `SUPABASE_LOCAL_DB_URL` / `SB_LOCAL_URL_DB` (local dev)

Notas operativas:
    - Ejecutar con un usuario que tenga permisos para crear schemas y ejecutar DDL.
    - Revisar `sql/migrations/tenant_init/tenant_base.sql` antes de aplicar.
    - Para provisioning en producción preferir RPCs `SECURITY DEFINER` o Edge
        Functions que llamen a RPCs que encapsulen la lógica con privilegios.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Optional

from backend.app.core.env_loader import load_env_file

try:
    import psycopg
    from psycopg import sql as psql
except Exception:  # pragma: no cover - graceful message
    print(
        "psycopg (psycopg[binary]) is required. Install with 'pip install psycopg[binary]'",
        file=sys.stderr,
    )
    raise


ROOT: Path = Path(__file__).resolve().parent.parent
DDL_PATH: Path = ROOT / "sql" / "migrations" / "tenant_init" / "tenant_base.sql"


def validate_tenant_id(tid: int) -> str:
    """Valida un tenant id entero y devuelve el nombre del schema.

    El formato del schema es `tenant_######` con 6 dígitos.
    """
    if tid < 1 or tid > 999999:
        raise ValueError("tenant_id must be between 1 and 999999")
    return f"tenant_{tid:06d}"


def read_ddl() -> str:
    """Lee y devuelve el contenido del DDL base para tenants."""
    if not DDL_PATH.exists():
        raise FileNotFoundError(f"DDL file not found: {DDL_PATH}")
    return DDL_PATH.read_text(encoding="utf-8")


def main() -> int:
    p: argparse.ArgumentParser = argparse.ArgumentParser()
    p.add_argument("--tenant-id", type=int, required=True)
    p.add_argument("--name", type=str, default=None)
    p.add_argument(
        "--db-url",
        type=str,
        default=os.environ.get("PRIMARY_DATABASE_URL")
        or os.environ.get("MASTER_DATABASE_URL"),
        help="URL de la base de datos (opcional). Si no se pasa, se busca PRIMARY_DATABASE_URL, MASTER_DATABASE_URL o SUPABASE_LOCAL_DB_URL en el entorno",
    )
    args: argparse.Namespace = p.parse_args()

    # Intento de cargar `.env.local` desde la raíz del repo para pruebas locales
    env_path: Path = ROOT / ".env.local"
    load_env_file(env_path)

    # Resolver la URL de DB con nombres fáciles y retrocompatibilidad
    # Preferimos: PRIMARY_DATABASE_URL, SUPABASE_LOCAL_DB_URL
    db_url: Optional[str] = (
        args.db_url
        or os.environ.get("PRIMARY_DATABASE_URL")
        or os.environ.get("MASTER_DATABASE_URL")
        or os.environ.get("SUPABASE_LOCAL_DB_URL")
        or os.environ.get("SB_LOCAL_URL_DB")
    )
    if not db_url:
        print(
            "Database URL not provided. Provide --db-url or set PRIMARY_DATABASE_URL / MASTER_DATABASE_URL / SUPABASE_LOCAL_DB_URL / SB_LOCAL_URL_DB",
            file=sys.stderr,
        )
        return 2

    schema: str = validate_tenant_id(args.tenant_id)

    ddl: str = read_ddl()

    # Conectarse a la base de datos maestra/local
    conn: Any = psycopg.connect(db_url)  # type: ignore[arg-type]
    try:
        with conn.transaction():
            with conn.cursor() as cur:
                # create schema if not exists (schema name validated)
                cur.execute(
                    psql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(
                        psql.Identifier(schema)
                    )
                )
                # set search_path and execute ddl (use Identifier to avoid injection)
                cur.execute(
                    psql.SQL("SET search_path TO {},public").format(
                        psql.Identifier(schema)
                    )
                )
                # execute DDL bundle; pass raw SQL string (multi-statement DDL).
                # Using a direct string here is intentional; psycopg accepts it at runtime.
                # Keep a type-ignore to satisfy static type checkers for dynamic SQL content.
                cur.execute(ddl)  # type: ignore[arg-type]
                # register in public.tenants if not exists
                cur.execute(
                    """
                    INSERT INTO public.tenants(tenant_id, name)
                    VALUES (%s, %s)
                    ON CONFLICT (tenant_id) DO UPDATE SET name = EXCLUDED.name
                    RETURNING id, schema_name
                    """,
                    (args.tenant_id, args.name or schema),
                )
                row: Optional[tuple] = cur.fetchone()
                print("Tenant registered:", row)
    finally:
        conn.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
