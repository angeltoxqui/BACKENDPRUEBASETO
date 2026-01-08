"""
Módulo: backend.app.models.users

Contiene el modelo ORM `Usuario` usado para gestión de cuentas en el
backend (autenticación, autorización y asociación con acciones del
sistema).

Función general:
- Definir la estructura persistente de usuarios (credenciales y rol).
- Proveer los campos mínimos para autenticación (username/password)
    y control de acceso (rol).

Notas:
- Se usa la sintaxis SQLAlchemy 2.0 (`Mapped[...]` + `mapped_column(...)`).
    Los comentarios en cada campo explican la intención y restricciones.
"""
from datetime import datetime
from typing import Optional

from app.models.base import Base  # referencia a la base declarativa del proyecto
from sqlalchemy import DateTime
from sqlalchemy import func
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


class Usuario(Base):
    """Modelo: Usuario

    Describe una cuenta de usuario del sistema y sus campos persistentes.

    Columnas / Campos:
    - `id` (int): PK autoincremental. Identificador único del usuario.
        Usado como referencia en logs, auditoría y relaciones.

    - `username` (str): nombre de usuario único. Se marca `unique=True`
        para evitar duplicados y `index=True` para acelerar búsquedas en
        procesos de login o lookup.

    - `password` (str): hash de la contraseña (no almacenar en claro).
        Debe guardar hashes producidos por algoritmos seguros (bcrypt, argon2).

    - `rol` (str): rol o nivel de acceso (ej.: 'admin', 'cajero', 'cocina').
        Utilizado por dependencias/guards para autorización en endpoints.

    - `fecha_creacion` (datetime): timestamp con zona horaria generado por
        el servidor al crear la cuenta (`server_default=func.now()`), útil para
        auditoría y ordenamiento.

    Notas:
    - No se exponen campos sensibles (ej. `password`) en los schemas de
        respuesta. Mantener hashing y validaciones en la capa de servicios.
    """

    __tablename__ = "user_account"

    # PK: identifica el usuario
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Nombre de usuario único y buscable (úsese para login)
    username: Mapped[str] = mapped_column(
        String(30), unique=True, index=True, nullable=False
    )

    # Hash de la contraseña (longitud suficiente para algos modernos)
    password: Mapped[str] = mapped_column(String(100), nullable=False)

    # Rol del usuario para autorización (p.ej. 'admin', 'cajero', 'cocina')
    rol: Mapped[str] = mapped_column(String(30), nullable=False)

    # Ejemplo: añadir timestamps, flags o relaciones en el futuro si se requiere
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Cliente(Base):
    """Modelo: Cliente

    Describe una cuenta de usuario del sistema y sus campos persistentes.

    Columnas / Campos:
    - `id` (int): PK autoincremental. Identificador único del usuario.
        Usado como referencia en logs, auditoría y relaciones.

    - `username` (str): nombre de usuario único. Se marca `unique=True`
        para evitar duplicados y `index=True` para acelerar búsquedas en
        procesos de login o lookup.

    - `password` (str): hash de la contraseña (no almacenar en claro).
        Debe guardar hashes producidos por algoritmos seguros (bcrypt, argon2).

    - `rol` (str): rol o nivel de acceso (ej.: 'admin', 'cajero', 'cocina').
        Utilizado por dependencias/guards para autorización en endpoints.

    - `fecha_creacion` (datetime): timestamp con zona horaria generado por
        el servidor al crear la cuenta (`server_default=func.now()`), útil para
        auditoría y ordenamiento.

    Notas:
    - No se exponen campos sensibles (ej. `password`) en los schemas de
        respuesta. Mantener hashing y validaciones en la capa de servicios.
    """

    __tablename__ = "clientes"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    documento: Mapped[str] = mapped_column(unique=True, nullable=False)
    email: Mapped[str] = mapped_column(unique=True, nullable=False)
    telefono: Mapped[str | None] = mapped_column(unique=True, nullable=True)
    nombre: Mapped[str] = mapped_column(index=True, nullable=True)
