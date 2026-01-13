from __future__ import annotations

import argparse
import socket
import subprocess
import sys
import time
from pathlib import Path
import os
from typing import Iterable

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
        import main as _main  # noqa: F401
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
        # dotenv not installed or failed — continue, we will read from os.environ
        return


def _print_missing(missing: Iterable[str]) -> None:
    print("ENV CHECK FAIL: missing or empty environment variables")
    for name in missing:
        print(f"- {name}")


def cmd_check_imports(_: argparse.Namespace) -> int:
    """Verifica que las variables de entorno críticas estén presentes.

    Usa pydantic si está disponible para una validación más clara.
    """
    _load_dotenv_if_available()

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

    # If pydantic is available, use it to validate presence and non-empty
    if BaseModel is not None:

        class _EnvModel(BaseModel):
            QR_BUCKET: str
            QR_EXPIRY_NOTICE_DAYS: str
            QR_BUCKET_ACCESS_KEY_ID: str
            QR_BUCKET_SECRET_ACCESS_KEY: str
            QR_BUCKET_ENDPOINT: str

            VOUCHER_BUCKET: str
            VOUCHER_BUCKET_ACCESS_KEY_ID: str
            VOUCHER_BUCKET_SECRET_ACCESS_KEY: str
            VOUCHER_BUCKET_ENDPOINT: str

        try:
            # pydantic will read values from environment if not provided
            _EnvModel()
            print("ENV CHECK OK")
            return 0
        except ValidationError as exc:  # type: ignore
            # Extract missing fields
            errors = getattr(exc, "errors", lambda: [])()
            missing = set()
            for e in errors:
                loc = e.get("loc") or []
                if loc:
                    missing.add(loc[0])
            _print_missing(sorted(missing))
            return 1

    # Fallback: simple os.environ checks
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        _print_missing(missing)
        return 1

    print("ENV CHECK OK")
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    cmd = [sys.executable, "-m", "pytest", *args.pytest_args]
    return subprocess.call(cmd, cwd=str(REPO_ROOT))


def cmd_runserver(args: argparse.Namespace) -> int:
    frontend_proc: subprocess.Popen | None = None

    if args.frontend:
        frontend_dir = REPO_ROOT / "frontend"
        if not frontend_dir.exists():
            print(f"Frontend dir not found: {frontend_dir}")
            return 1

        if _is_port_open(args.frontend_host, args.frontend_port):
            print(
                f"Frontend server port already in use: {args.frontend_host}:{args.frontend_port}"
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
            f"FRONTEND URL: http://{args.frontend_host}:{args.frontend_port}/login.html",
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

    sp = sub.add_parser("imports", help="Chequeo rápido de imports + frontend /api/v1")
    sp.set_defaults(func=cmd_imports)

    sp = sub.add_parser(
        "check-imports", help="Verifica variables de entorno críticas (QR/VOUCHER)"
    )
    sp.set_defaults(func=cmd_check_imports)

    # Nota: usamos parse_known_args en main() para permitir flags como `-q` sin requerir `--`.
    for name in ("tests", "test"):
        sp = sub.add_parser(name, help="Ejecuta pytest")
        sp.add_argument("pytest_args", nargs="*")
        sp.set_defaults(func=cmd_test)

    sp = sub.add_parser("runserver", help="Levanta backend y (opcional) frontend")
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--port", type=int, default=8000)
    sp.add_argument("--reload", action="store_true")
    sp.add_argument("--frontend", dest="frontend", action="store_true", default=True)
    sp.add_argument("--no-frontend", dest="frontend", action="store_false")
    sp.add_argument("--frontend-host", default="127.0.0.1")
    sp.add_argument("--frontend-port", type=int, default=5173)
    sp.set_defaults(func=cmd_runserver)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args, unknown = parser.parse_known_args(argv)
    if getattr(args, "command", None) in {"tests", "test"} and unknown:
        # Pasar cualquier flag desconocido directamente a pytest (ej. `-q`, `-k`, etc.)
        args.pytest_args = [*getattr(args, "pytest_args", []), *unknown]
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
