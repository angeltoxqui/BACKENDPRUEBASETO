from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from collections.abc import Iterable

try:
    from pydantic import BaseModel, ValidationError
except Exception:  # pragma: no cover - pydantic optional for the check
    BaseModel = None  # type: ignore
    ValidationError = Exception  # type: ignore

REPO_ROOT = Path(__file__).resolve().parent


def _add_backend_to_path() -> None:
    backend_dir = REPO_ROOT / "backend"
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))


def _is_port_open(host: str, port: int, timeout_s: float = 0.2) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            return True
    except OSError:
        return False


def cmd_imports(_: argparse.Namespace) -> int:
    _add_backend_to_path()

    try:
        import backend.main as _main  # noqa: F401
    except Exception as exc:
        print("IMPORT CHECK FAIL: backend/main.py import\n", exc)
        return 1

    required = [
        REPO_ROOT / "frontend" / "login.html",
        REPO_ROOT / "frontend" / "pos.html",
        REPO_ROOT / "frontend" / "cocina.html",
        REPO_ROOT / "frontend" / "admin.html",
        REPO_ROOT / "frontend" / "reportes.html",
        REPO_ROOT / "frontend" / "register.html",
        REPO_ROOT / "frontend" / "logout.html",
        REPO_ROOT / "frontend" / "superadmin-login.html",
        REPO_ROOT / "frontend" / "superadmin-dashboard.html",
        REPO_ROOT / "frontend" / "superadmin-tenant-create.html",
    ]

    missing = [p for p in required if not p.exists()]
    if missing:
        print("IMPORT CHECK FAIL: missing frontend files")
        for p in missing:
            print(f"- {p}")
        return 1

    must_contain = "/api/v1"
    bad = []
    for p in required:
        text = p.read_text(encoding="utf-8", errors="replace")
        if must_contain not in text:
            bad.append(p)
    if bad:
        print("IMPORT CHECK FAIL: frontend not aligned to /api/v1")
        for p in bad:
            print(f"- {p}")
        return 1

    print("IMPORT CHECK OK")
    return 0


def _load_dotenv_if_available() -> None:
    try:
        from dotenv import load_dotenv  # type: ignore

        env_path = REPO_ROOT / ".env"
        if env_path.exists():
            load_dotenv(dotenv_path=str(env_path))
    except Exception:
        # dotenv not installed or failed — continue.
        # We will read from os.environ.
        return


def _print_missing(missing: Iterable[str]) -> None:
    print("ENV CHECK FAIL: missing or empty environment variables")
    for name in missing:
        print(f"- {name}")


def cmd_check_imports(_: argparse.Namespace) -> int:
    """Verifica que las variables de entorno críticas estén presentes.

    Usa pydantic si está disponible para una validación más clara.
    """
    # Ensure backend is importable and let Settings load the .env
    # (pydantic-settings).
    _add_backend_to_path()
    try:
        from app.core.config import (  # type: ignore[import-not-found]
            get_settings,
        )

        settings = get_settings()
    except Exception as exc:  # pragma: no cover - import/config error
        print(
            "ENV CHECK FAIL: could not load settings from " "backend/app/core/config.py"
        )
        print(exc)
        return 1

    required = [
        # QR
        "QR_BUCKET",
        "QR_EXPIRY_NOTICE_DAYS",
        "QR_BUCKET_ACCESS_KEY_ID",
        "QR_BUCKET_SECRET_ACCESS_KEY",
        "QR_BUCKET_ENDPOINT",
        # VOUCHER
        "VOUCHER_BUCKET",
        "VOUCHER_BUCKET_ACCESS_KEY_ID",
        "VOUCHER_BUCKET_SECRET_ACCESS_KEY",
        "VOUCHER_BUCKET_ENDPOINT",
    ]

    missing = []
    for name in required:
        # Prefer attribute access on settings to reflect pydantic defaults.
        val = getattr(settings, name, None)
        if val is None or (isinstance(val, str) and val.strip() == ""):
            missing.append(name)

    if missing:
        _print_missing(missing)
        return 1

    print("ENV CHECK OK")
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    cmd = [sys.executable, "-m", "pytest", *args.pytest_args]
    return subprocess.call(cmd, cwd=str(REPO_ROOT))


def _cmd_test_with_marker(expr: str, args: argparse.Namespace) -> int:
    pytest_args = ["-m", expr, *args.pytest_args]
    cmd = [sys.executable, "-m", "pytest", *pytest_args]
    return subprocess.call(cmd, cwd=str(REPO_ROOT))


def cmd_test_unit(args: argparse.Namespace) -> int:
    return _cmd_test_with_marker("not integration", args)


def cmd_test_integration(args: argparse.Namespace) -> int:
    return _cmd_test_with_marker("integration", args)


def cmd_test_all(args: argparse.Namespace) -> int:
    # Por defecto corre todo (unit + integración).
    return cmd_test(args)


def cmd_db_check(_: argparse.Namespace) -> int:
    """Smoke test: conexión a la base de datos.

    (Construida desde GCLOUD_* o DATABASE_URL).
    """
    script = REPO_ROOT / "backend" / "scripts" / "db_connection_test.py"
    if not script.exists():
        print(f"DB CHECK FAIL: script no encontrado: {script}")
        return 1
    cmd = [sys.executable, str(script)]
    return subprocess.call(cmd, cwd=str(REPO_ROOT))


def cmd_cloudsql_check(_: argparse.Namespace) -> int:
    """Ejecuta el smoke test de conexión usando Cloud SQL Python Connector."""
    script = REPO_ROOT / "backend" / "scripts" / "cloudsql_connection_test.py"
    if not script.exists():
        print(f"CLOUDSQL CHECK FAIL: script no encontrado: {script}")
        return 1
    cmd = [sys.executable, str(script)]
    return subprocess.call(cmd, cwd=str(REPO_ROOT))


def _restore_env_var(name: str, original: str | None) -> None:
    if original is None:
        os.environ.pop(name, None)
    else:
        os.environ[name] = original


def cmd_migrate(args: argparse.Namespace) -> int:
    """Ejecuta migraciones Alembic: upgrade (por defecto a head).

    Implementación recomendada por Alembic:
    - alembic.config.Config
    - alembic.command.upgrade
    """
    _load_dotenv_if_available()
    _add_backend_to_path()

    alembic_ini = REPO_ROOT / "backend" / "alembic.ini"
    if not alembic_ini.exists():
        print(f"MIGRATE FAIL: alembic.ini no encontrado: {alembic_ini}")
        return 1

    try:
        from alembic import command
        from alembic.config import Config
    except Exception as exc:
        print("MIGRATE FAIL: Alembic no está instalado o no se pudo importar")
        print(exc)
        return 1

    revision: str = args.revision
    db_choice: str = args.db
    override_url: str | None = args.url

    orig_master = os.environ.get("MASTER_DATABASE_URL")
    orig_default = os.environ.get("DATABASE_URL")
    try:
        if override_url:
            if db_choice == "master":
                os.environ["MASTER_DATABASE_URL"] = override_url
            else:
                os.environ["DATABASE_URL"] = override_url

        # env.py prioriza MASTER_DATABASE_URL; si queremos migrar "default",
        # lo vaciamos explícitamente en esta ejecución.
        if db_choice == "default":
            os.environ["MASTER_DATABASE_URL"] = ""

        if db_choice == "master":
            effective = (os.environ.get("MASTER_DATABASE_URL") or "").strip()
            if not effective:
                print("MIGRATE FAIL: falta MASTER_DATABASE_URL (o usa --url)")
                return 1
        else:
            effective = (os.environ.get("DATABASE_URL") or "").strip()
            if not effective:
                print("MIGRATE FAIL: falta DATABASE_URL (o usa --url)")
                return 1

        cfg = Config(str(alembic_ini))
        command.upgrade(cfg, revision)
        print(f"MIGRATE OK: upgrade a {revision}")
        return 0
    finally:
        _restore_env_var("MASTER_DATABASE_URL", orig_master)
        _restore_env_var("DATABASE_URL", orig_default)


def cmd_makemigrations(args: argparse.Namespace) -> int:
    """Crea una migración Alembic nueva.

    Equivalente a:
    - alembic revision -m "..." --autogenerate
    """
    _load_dotenv_if_available()
    _add_backend_to_path()

    alembic_ini = REPO_ROOT / "backend" / "alembic.ini"
    if not alembic_ini.exists():
        print(f"MAKEMIGRATIONS FAIL: alembic.ini no encontrado: {alembic_ini}")
        return 1

    try:
        from alembic import command
        from alembic.config import Config
    except Exception as exc:
        print("MAKEMIGRATIONS FAIL: Alembic no está instalado " "o no se pudo importar")
        print(exc)
        return 1

    message: str = args.message
    db_choice: str = args.db
    override_url: str | None = args.url

    orig_master = os.environ.get("MASTER_DATABASE_URL")
    orig_default = os.environ.get("DATABASE_URL")
    try:
        if override_url:
            if db_choice == "master":
                os.environ["MASTER_DATABASE_URL"] = override_url
            else:
                os.environ["DATABASE_URL"] = override_url

        if db_choice == "default":
            os.environ["MASTER_DATABASE_URL"] = ""

        if db_choice == "master":
            effective = (os.environ.get("MASTER_DATABASE_URL") or "").strip()
            if not effective:
                print("MAKEMIGRATIONS FAIL: falta MASTER_DATABASE_URL " "(o usa --url)")
                return 1
        else:
            effective = (os.environ.get("DATABASE_URL") or "").strip()
            if not effective:
                print("MAKEMIGRATIONS FAIL: falta DATABASE_URL (o usa --url)")
                return 1

        cfg = Config(str(alembic_ini))
        command.revision(cfg, message=message, autogenerate=True)
        print(f"MAKEMIGRATIONS OK: {message}")
        return 0
    finally:
        _restore_env_var("MASTER_DATABASE_URL", orig_master)
        _restore_env_var("DATABASE_URL", orig_default)


def cmd_runserver(args: argparse.Namespace) -> int:
    frontend_proc: subprocess.Popen | None = None

    if args.frontend:
        frontend_dir = REPO_ROOT / "frontend"
        if not frontend_dir.exists():
            print(f"Frontend dir not found: {frontend_dir}")
            return 1

        if _is_port_open(args.frontend_host, args.frontend_port):
            print(
                "Frontend server port already in use: "
                f"{args.frontend_host}:{args.frontend_port}"
            )
            return 1

        frontend_cmd = [
            sys.executable,
            "-m",
            "http.server",
            str(args.frontend_port),
            "--bind",
            args.frontend_host,
        ]
        frontend_proc = subprocess.Popen(
            frontend_cmd,
            cwd=str(frontend_dir),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        print("=" * 60)
        print(
            "FRONTEND URL: "
            f"http://{args.frontend_host}:{args.frontend_port}/login.html",
            flush=True,
        )
        print("=" * 60)

    uvicorn_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "main:app",
        "--app-dir",
        "backend",
        "--host",
        args.host,
        "--port",
        str(args.port),
    ]
    if args.reload:
        uvicorn_cmd.append("--reload")

    try:
        return subprocess.call(uvicorn_cmd, cwd=str(REPO_ROOT))
    finally:
        if frontend_proc is not None:
            frontend_proc.terminate()
            for _ in range(20):
                if frontend_proc.poll() is not None:
                    break
                time.sleep(0.05)
            if frontend_proc.poll() is None:
                frontend_proc.kill()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="manage.py")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser(
        "imports",
        help="Chequeo rápido de imports + frontend /api/v1",
    )
    sp.set_defaults(func=cmd_imports)

    sp = sub.add_parser(
        "check-imports",
        help="Verifica variables de entorno críticas (QR/VOUCHER)",
    )
    sp.set_defaults(func=cmd_check_imports)

    sp = sub.add_parser(
        "migrate",
        help="Ejecuta migraciones Alembic (upgrade)",
    )
    sp.add_argument("--db", choices=["master", "default"], default="master")
    sp.add_argument(
        "--url",
        default=None,
        help="Override URL para esta ejecución",
    )
    sp.add_argument(
        "--revision", default="head", help="Revisión destino (default: head)"
    )
    sp.set_defaults(func=cmd_migrate)

    sp = sub.add_parser(
        "makemigrations",
        help="Crea una migración Alembic (autogenerate)",
    )
    sp.add_argument(
        "-m",
        "--message",
        required=True,
        help='Mensaje de la migración (equiv. a alembic revision -m "...")',
    )
    sp.add_argument("--db", choices=["master", "default"], default="master")
    sp.add_argument(
        "--url",
        default=None,
        help="Override URL para esta ejecución",
    )
    sp.set_defaults(func=cmd_makemigrations)

    # Nota: usamos parse_known_args en main() para permitir flags como `-q`
    # sin requerir `--`.
    for name in ("tests", "test"):
        sp = sub.add_parser(name, help="Ejecuta pytest")
        sp.add_argument("pytest_args", nargs="*")
        sp.set_defaults(func=cmd_test)

    sp = sub.add_parser(
        "test-unit",
        help='Ejecuta solo unit tests (equiv. a pytest -m "not integration")',
    )
    sp.add_argument("pytest_args", nargs="*")
    sp.set_defaults(func=cmd_test_unit)

    sp = sub.add_parser(
        "test-integration",
        help="Ejecuta solo integration tests (equiv. a pytest -m integration)",
    )
    sp.add_argument("pytest_args", nargs="*")
    sp.set_defaults(func=cmd_test_integration)

    for name in ("test-all", "all_test"):
        sp = sub.add_parser(
            name,
            help="Ejecuta unit + integration juntos (equiv. a pytest)",
        )
        sp.add_argument("pytest_args", nargs="*")
        sp.set_defaults(func=cmd_test_all)

    sp = sub.add_parser(
        "db-check",
        help=(
            "Prueba conexión a la base de datos " "(usa GCLOUD_* para construir URL)"
        ),
    )
    sp.set_defaults(func=cmd_db_check)

    sp = sub.add_parser(
        "cloudsql-check",
        help="Prueba conexión usando Cloud SQL Python Connector (GCLOUD_*)",
    )
    sp.set_defaults(func=cmd_cloudsql_check)

    sp = sub.add_parser(
        "runserver",
        help="Levanta backend y (opcional) frontend",
    )
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--port", type=int, default=8000)
    sp.add_argument("--reload", action="store_true")
    sp.add_argument(
        "--frontend",
        dest="frontend",
        action="store_true",
        default=True,
    )
    sp.add_argument("--no-frontend", dest="frontend", action="store_false")
    sp.add_argument("--frontend-host", default="127.0.0.1")
    sp.add_argument("--frontend-port", type=int, default=5173)
    sp.set_defaults(func=cmd_runserver)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args, unknown = parser.parse_known_args(argv)
    if (
        getattr(args, "command", None)
        in {
            "tests",
            "test",
            "test-unit",
            "test-integration",
            "test-all",
            "all_test",
        }
        and unknown
    ):
        # Pasar cualquier flag desconocido directamente a pytest
        # (ej. `-q`, `-k`, etc.).
        args.pytest_args = [*getattr(args, "pytest_args", []), *unknown]
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
