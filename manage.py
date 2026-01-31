from __future__ import annotations

import argparse
from pathlib import Path

from tools.handlers.cmd_tools import (
    cmd_runserver,
    cmd_check_imports,
    cmd_test_unit,
    cmd_test_integration,
    cmd_test_all,
    cmd_check_supabase,
    cmd_debug_config,
)


REPO_ROOT = Path(__file__).resolve().parent


def build_parser() -> argparse.ArgumentParser:
    """
    Construye el parser de argumentos para manage.py.
    variables:
        - commande_parser: argparse.ArgumentParser - El parser perrmite definir comandos y opciones en strings.
        - command_group: argparse._SubParsersAction - Permite definir subcomandos.
        - *_parser: argparse.ArgumentParser - Parser para cada subcomando.

    parameters:
        None
    Returns:
        argparse.ArgumentParser: El parser configurado.
    """
    command_parser = argparse.ArgumentParser(prog="manage.py")
    command_group = command_parser.add_subparsers(dest="command", required=True)

    check_imports_parser = command_group.add_parser(
        "check-imports",
        help="Verifica variables de entorno críticas (QR/VOUCHER)",
    )
    check_imports_parser.set_defaults(func=cmd_check_imports)

    # Nota: usamos parse_known_args en main() para permitir flags como `-q`
    # sin requerir `--`.
    for name in ("test",):
        test_parser = command_group.add_parser(name, help="Ejecuta pytest")
        test_parser.add_argument("pytest_args", nargs="*")
        test_parser.set_defaults(func=cmd_test_all)
    test_unit_parser = command_group.add_parser(
        "test-unit",
        help="Ejecuta unit + integration juntos (equiv. a pytest)",
    )
    test_unit_parser.add_argument("pytest_args", nargs="*")
    test_unit_parser.set_defaults(func=cmd_test_unit)
    test_integration_parser = command_group.add_parser(
        "test-integration",
        help="Ejecuta solo pruebas de integración",
    )
    test_integration_parser.add_argument("pytest_args", nargs="*")
    test_integration_parser.set_defaults(func=cmd_test_integration)

    supabase_check_parser = command_group.add_parser(
        "supabase-check",
        help=(
            "Verifica la conexión a Supabase o la validez de las variables de entorno relacionadas"
        ),
    )
    supabase_check_parser.set_defaults(func=cmd_check_supabase)

    # Important: Esta funcion nos pemrite debuguear la configuracion del backend
    debug_config_parser = command_group.add_parser(
        "debug-config",
        help="Muestra configuración detallada (variables env, cliente Supabase, etc.)",
    )
    debug_config_parser.set_defaults(func=cmd_debug_config)

    runserver_parser = command_group.add_parser(
        "runserver",
        help="Levanta backend y (opcional) frontend",
    )
    runserver_parser.add_argument("--host", default="127.0.0.1")
    runserver_parser.add_argument("--port", type=int, default=8000)
    runserver_parser.add_argument("--reload", action="store_true")
    runserver_parser.add_argument(
        "--frontend",
        dest="frontend",
        action="store_true",
        default=True,
    )
    runserver_parser.add_argument(
        "--no-frontend", dest="frontend", action="store_false"
    )
    runserver_parser.add_argument("--frontend-host", default="127.0.0.1")
    runserver_parser.add_argument("--frontend-port", type=int, default=5173)
    runserver_parser.set_defaults(func=cmd_runserver)

    return command_parser


def main(argv: list[str] | None = None) -> int:
    """
    Punto de entrada principal para manage.py.
    Paramethers:
        - argv (list[str] | None): lista de argumentos de línea de comandos. Si es None, usa sys.argv.
    Returns:
        - int: código de salida del comando ejecutado.
    """
    parser = build_parser()
    args, unknown = parser.parse_known_args(argv)
    if getattr(args, "command", None) in {"test", "test-all"} and unknown:
        # Pasar cualquier flag desconocido directamente a pytest
        # (ej. `-q`, `-k`, etc.).
        args.pytest_args = [*getattr(args, "pytest_args", []), *unknown]
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
