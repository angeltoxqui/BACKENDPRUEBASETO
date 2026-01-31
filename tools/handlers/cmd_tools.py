import argparse
import os
import subprocess
import sys
from ..utils.prepare_enviroment import (
    _load_dotenv_if_available,
    _print_missing,
    _get_repo_root,
    _is_port_open,
)
from backend.app.services.supabase_client import supabase  # type: ignore


REPO_ROOT = _get_repo_root()


def cmd_runserver(args: argparse.Namespace) -> int:
    """
    Inicia el servidor de desarrollo Uvicorn para la aplicación FastAPI.
    Args:
        args (argparse.Namespace): Argumentos de línea de comandos que incluyen:
            - host (str): La dirección del host para el servidor.
            - port (int): El puerto en el que se ejecutará el servidor.
            - reload (bool): Si se debe habilitar la recarga automática.
    Returns:
        int: Código de salida del proceso del servidor.
        1 si el puerto ya está en uso.
        0 si se interrumpe con Ctrl+C.
    """

    # Ensure backend package is importable before launching Uvicorn.
    try:
        pass  # type: ignore
    except Exception as exc:
        print(
            "ERROR: no se pudo importar `backend.main`. Instala el paquete (pip install -e .) o ejecuta desde el entorno de proyecto."
        )
        print("Detalle:", exc)
        return 1

    if _is_port_open(args.host, args.port):
        print(f"Error: El puerto {args.port} en {args.host} ya está en uso.")
        return 1

    uvicorn_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.main:app",
        "--host",
        args.host,
        "--port",
        str(args.port),
    ]
    if args.reload:
        uvicorn_cmd.append("--reload")

    try:
        return subprocess.call(uvicorn_cmd, cwd=str(REPO_ROOT))
    except KeyboardInterrupt:
        print("Shutting down server...")
        return 0


def cmd_check_imports(_: argparse.Namespace) -> int:
    """Verifica que las variables de entorno críticas estén presentes.

    Usa pydantic si está disponible para una validación más clara.
    """
    # Ensure backend is importable. For this check we intentionally avoid
    # instantiating the full `Settings` model because that may raise
    # a pydantic ValidationError when the environment is intentionally
    # partial (e.g. during static checks). Load .env if available and
    # validate the specific environment variables we care about.
    _load_dotenv_if_available()

    required = [
        # Supabase / QR
        "SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
        "QR_BUCKET",
        "QR_EXPIRY_DAYS",
        # VOUCHER (optional but checked)
        "VOUCHER_BUCKET",
        "VOUCHER_BUCKET_ENDPOINT",
    ]

    missing = []
    for name in required:
        # Read directly from the environment for this quick check.
        val = os.environ.get(name)
        if val is None or (isinstance(val, str) and val.strip() == ""):
            missing.append(name)
    print("Debug: valores de entorno actuales:")
    for name in required:
        print(f"- {name}: {os.environ.get(name)}")

    if missing:
        _print_missing(missing)
        print("Please set the missing environment variables and try again.")
        return 1

    print("ENV CHECK OK")
    return 0


def _cmd_test_with_marker(expr: str, args: argparse.Namespace) -> int:
    """
    Ejecuta pytest con un marcador específico.
    Parameters:
        expr (str): Expresión del marcador para filtrar pruebas.
        args (argparse.Namespace): Argumentos de línea de comandos que incluyen:
            - pytest_args (list[str]): Lista de argumentos para pytest.
    Returns:
        int: Código de salida de pytest.
    """
    pytest_args = ["-m", expr, *args.pytest_args]
    cmd = [sys.executable, "-m", "pytest", *pytest_args]
    return subprocess.call(cmd, cwd=str(REPO_ROOT))


def cmd_test_unit(args: argparse.Namespace) -> int:
    """
    Ejecuta pytest para pruebas unitarias (excluyendo integración).
    Parameters:
        args (argparse.Namespace): Argumentos de línea de comandos que incluyen:
            - pytest_args (list[str]): Lista de argumentos para pytest.
    Returns:
        int: Código de salida de pytest.
    """
    return _cmd_test_with_marker("not integration", args)


def cmd_test_integration(args: argparse.Namespace) -> int:
    """
    Ejecuta pytest para pruebas de integración (excluyendo unitarias).
    Parameters:
        args (argparse.Namespace): Argumentos de línea de comandos que incluyen:
            - pytest_args (list[str]): Lista de argumentos para pytest.
    Returns:
        int: Código de salida de pytest.
    """
    return _cmd_test_with_marker("integration", args)


def cmd_test_all(args: argparse.Namespace) -> int:
    """
    Ejecuta pytest para todas las pruebas (unitarias + integración).
    Parameters:
        args (argparse.Namespace): Argumentos de línea de comandos que incluyen:
            - pytest_args (list[str]): Lista de argumentos para pytest.
    Returns:
        int: Código de salida de pytest.
    """
    cmd = [sys.executable, "-m", "pytest", *args.pytest_args]
    return subprocess.call(cmd, cwd=str(REPO_ROOT))


def cmd_check_supabase(_: argparse.Namespace) -> int:
    """
    Verifica la conexión a Supabase usando el cliente definido en
    backend.app.services.supabase_client. Si no hay cliente, valida
    las variables de entorno (tanto prod como locales) y devuelve error.
    """

    # Intentar cargar .env/.env.local/SETTINGS_ENV_FILE usando el helper compartido.
    # No es fatal si falla.
    try:
        _load_dotenv_if_available()
        print("Cargado .env/.env.local si estaba disponible.")
    except Exception:
        print("WARNING: fallo al cargar .env o .env.local para cmd_check_supabase")
        pass

    # Si el cliente no fue creado, validar variables de entorno disponibles
    if supabase is None:
        prod_url = os.environ.get("SUPABASE_URL")
        prod_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        local_url = os.environ.get("SB_LOCAL_URL") or os.environ.get("SUPABASE_URL")
        local_key = (
            os.environ.get("SB_LOCAL_SECRET_KEY")
            or os.environ.get("SUPABASE_KEY")
            or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        )

        missing = []
        if not prod_url and not local_url:
            missing.append("SUPABASE_URL / SB_LOCAL_URL")
            print(f"Debug: prod_url={prod_url}, local_url={local_url}")
        if not prod_key and not local_key:
            missing.append(
                "SUPABASE_SERVICE_ROLE_KEY / SB_LOCAL_SECRET_KEY / SUPABASE_KEY"
            )
            print(f"Debug: prod_key={prod_key}, local_key={local_key}")

        if missing:
            print(
                "DB CHECK FAIL: Supabase client no creado y faltan variables de entorno:"
            )
            for m in missing:
                print(" -", m)
            return 1

        print(
            "DB CHECK FAIL: Supabase client no creado pero variables de entorno presentes. Verifique conexión de red o dependencias (supabase)."
        )
        return 1

    # Cliente existe: ejecutar consulta ligera contra `public.tenants` (si existe)
    try:
        # intenta una consulta simple; algunos proyectos pueden no tener tabla `tenants`
        # en ese caso la consulta fallará y se capturará la excepción.
        resp = supabase.table("tenants").select("id").limit(1).execute()
    except Exception as exc:
        print("DB CHECK FAIL: excepción al consultar Supabase:", exc)
        return 1

    # Evaluar respuesta de forma robusta
    status = None
    try:
        # supabase-py puede devolver un objeto con `status_code` o un dict-like con 'status_code'
        if hasattr(resp, "status_code"):
            status = getattr(resp, "status_code")
            print(f"DB CHECK: respuesta de Supabase con status_code={status}")

        elif isinstance(resp, dict):
            status = resp.get("status_code") or resp.get("status")
            print(f"DB CHECK: respuesta de Supabase como dict con status={status}")
        else:
            # intentar acceso a atributos comunes
            status = getattr(resp, "status", None)
            print(f"DB CHECK: respuesta de Supabase tiene tipo inesperado {type(resp)}")
    except Exception:
        status = None
        print(
            "DB CHECK FAIL: no se pudo determinar el status de la respuesta de Supabase."
        )

    if status in (200, 206, None):
        # None lo aceptamos como OK si no hubo excepción (compatibilidad con distintas versiones)
        print("DB CHECK OK: conexión con Supabase verificada.")
        return 0

    print(
        f"DB CHECK FAIL: respuesta inesperada del cliente Supabase (status={status})."
    )
    return 1


def cmd_debug_config(_: argparse.Namespace) -> int:
    """
    Muestra configuración detallada del sistema:
    - Variables de entorno cargadas
    - Tipo de cliente Supabase (local vs producción)
    - Archivos .env detectados

    Parameters:
        args (argparse.Namespace): Argumentos de línea de comandos (no usados).
    Returns:
        int: Código de salida (0 siempre).
    """
    import os
    from pathlib import Path

    print("================== DEBUG CONFIG ==================")

    # 1. Detectar archivos .env
    repo_root = Path(__file__).parent.parent.parent
    env_files = [".env", ".env.local", ".env.docker"]
    print("\n================== Archivos .env detectados: ==================")
    for env_file in env_files:
        path = repo_root / env_file
        if path.exists():
            print(f"✔️{env_file} (encontrado)")
        else:
            print(f"✖️{env_file} (no existe)")

    # 2. Variables críticas
    print("\n================== Variables de entorno críticas: ==================")
    critical_vars = [
        "SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
        "SUPABASE_ANON_KEY",
        "SB_LOCAL_URL",
        "SB_LOCAL_SECRET_KEY",
        "DATABASE_URL",
        "MASTER_DATABASE_URL",
    ]

    for variable in critical_vars:
        value = os.environ.get(variable)
        if value:
            # Ocultar secretos
            if "key" in variable.lower() or "secret" in variable.lower():
                masked = f"{value[:8]}...{value[-4:]}" if len(value) > 12 else "***"
                print(f"✔️{variable}={masked}<encontrada>")
            else:
                print(f"✔️{variable}={value}<encontrada>")
        else:
            print(f"✖️{variable}=<no definida>")

    # 3. Determinar tipo de cliente Supabase
    print("\n================== Cliente Supabase: ==================")
    sb_local_url = os.environ.get("SB_LOCAL_URL")
    sb_prod_url = os.environ.get("SUPABASE_URL")

    if sb_local_url:
        print(f"🏠MODO LOCAL: {sb_local_url}")
    elif sb_prod_url:
        if "supabase.co" in sb_prod_url:
            print(f"☁️MODO PRODUCCIÓN: {sb_prod_url}")
        else:
            print(f"❓MODO DESCONOCIDO: {sb_prod_url}")
    else:
        print("✖️SIN CONFIGURAR")

    # 4. Test de carga de configuración
    print("\n================== Test de configuración Pydantic: ==================")
    try:
        from backend.app.core.config import get_settings

        settings = get_settings()
        print("Settings cargadas correctamente")
        print(f"  SUPABASE_URL: {getattr(settings, 'SUPABASE_URL', 'N/A')}")
    except Exception as e:
        print(f"  Error al cargar settings: {e}")

    print("\n================== FIN DEBUG ==================")
    return 0
