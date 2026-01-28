"""Utilities para carga de archivos .env en el proyecto.

Proporciona `load_env_file(path: Path)` que lee pares KEY=VALUE simples
y establece variables en `os.environ` solo si no existen (no sobrescribe).
Diseñado para uso en desarrollo local y pruebas.
"""

from __future__ import annotations

from pathlib import Path
import os


def load_env_file(path: Path) -> None:
    """Carga variables desde `path` (archivo simple KEY=VALUE).

    No sobreescribe variables ya presentes en `os.environ`.
    """
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)
