"""
Utilidades para preparar el entorno de ejecución.
Este modulo contiene funciones auxiliares para verificar puertos
y otras tareas relacionadas con la preparación del entorno.

Funcionalidades:
- Comprobar si un puerto TCP está abierto en un host dado(_is_port_open).
- Imprimir variables de entorno faltantes o vacías(_print_missing).
- Cargar variables de entorno desde un archivo .env si está disponible(_load_dotenv_if_available).
"""

import socket
from collections.abc import Iterable
import os
import importlib.util
from pathlib import Path


def _is_port_open(host: str, port: int, timeout_s: float = 0.2) -> bool:
    """Comprueba si un puerto TCP en un host dado está abierto.

    Intenta establecer una conexión TCP al (host, port) dentro del tiempo
    de espera especificado. Devuelve True si la conexión se establece
    correctamente, o False en caso de error/timeout.
    Args:
        host (str): El host al que conectarse (por ejemplo, 'localhost' o '127.0.0.1').
        port (int): El puerto TCP a comprobar.
        timeout_s (float): Tiempo de espera en segundos para la conexión.
    Returns:
        bool: True si el puerto está abierto, False en caso contrario.
    """
    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            return True
    except OSError:
        return False


def _print_missing(missing: Iterable[str]) -> None:
    """
    Imprime una lista de variables de entorno faltantes o vacías.
    Parameters:
        missing (Iterable[str]): Nombres de las variables de entorno faltantes.
    Returns:
        None
    """
    print("ENV CHECK FAIL: missing or empty environment variables")
    for name in missing:
        print(f"- {name}")


def _load_dotenv_if_available() -> None:
    """
    Intenta cargar variables de entorno desde un archivo .env si
    python-dotenv está instalado y un archivo .env está presente.
    Si no se encuentra python-dotenv o no hay un archivo .env, no hace nada.

    Parameters:
        None
    Returns:
        None
    """
    try:
        # Importar load_dotenv de python-dotenv
        from dotenv import load_dotenv  # type: ignore
    except Exception:
        print("WARNING: python-dotenv no está instalado, omitiendo carga de .env")
        return

    # Resolver la raíz del repositorio relativa a este archivo: tools/utils -> repo root = ../..
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    candidates: list[str] = []
    explicit = os.environ.get("SETTINGS_ENV_FILE")
    if explicit:
        # Intentar explícito tal como se da, y relativo a la raíz del repositorio
        candidates.append(explicit)
        candidates.append(os.path.join(repo_root, explicit))

    # Preferir .env.local si existe (común para per-developer overrides)
    candidates.append(os.path.join(repo_root, ".env.local"))

    # Valor predeterminado: repo_root/.env
    candidates.append(os.path.join(repo_root, ".env"))

    for candidate in candidates:
        if not candidate:
            continue
        path = candidate if os.path.isabs(candidate) else os.path.abspath(candidate)
        if os.path.exists(path):
            try:
                # No sobrescribir variables ya presentes en el entorno por defecto
                load_dotenv(dotenv_path=path, override=False)
            except Exception:
                # Si la carga falla por cualquier motivo, omitir y continuar
                print(f"WARNING: fallo al cargar variables de entorno desde {path}")
                print("Continuando sin cargar .env")
                continue
            return


def _get_repo_root() -> Path:
    """
    Determina la raíz del repositorio de forma robusta en diferentes entornos.
    Estrategia:
    1) Intentar resolver desde el paquete `backend` si está instalado.
    2) Intentar desde la variable de entorno `PROJECT_ROOT`
    3) Fallback: derivar relativo a este archivo
    Returns:
        Path: La ruta absoluta a la raíz del repositorio.
    """

    # 1) Intentar resolver desde el paquete `backend` si está instalado.
    backend_spec = importlib.util.find_spec("backend")
    if backend_spec is not None:
        origin = getattr(backend_spec, "origin", None)
        if origin:
            backend_dir = Path(origin).resolve().parent
            return backend_dir.parent
        # namespace package fallback
        locations = getattr(backend_spec, "submodule_search_locations", None)
        if locations:
            backend_dir = Path(next(iter(locations))).resolve()
            return backend_dir.parent

    # 2) Intentar desde la variable de entorno `PROJECT_ROOT`
    env_root = os.environ.get("PROJECT_ROOT")
    if env_root:
        return Path(env_root).resolve()

    # 3) Fallback: derivar relativo a este archivo
    return Path(__file__).resolve().parents[2]


def _restore_env_var(name: str, original: str | None) -> None:
    """
    Restaura una variable de entorno a su valor original.
    Si el valor original es None, elimina la variable de entorno.
    Parameters:
        name (str): Nombre de la variable de entorno.
        original (str | None): Valor original de la variable de entorno.
    Returns:
        None
    """
    if original is None:
        os.environ.pop(name, None)
    else:
        os.environ[name] = original
