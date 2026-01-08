"""Schemas para usuarios y autenticación.

Contiene payloads para crear usuarios, respuestas serializables desde ORM
y el request de login. Documentado con docstrings por clase.
"""
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict


class UsuarioCreate(BaseModel):
    """Payload para crear un usuario.

    - `username`: identificador público
    - `password`: contraseña en claro (será hasheada en la capa de servicio)
    - `rol`: rol asignado (ej. 'admin', 'cocinero', 'mesero')
    """

    username: str
    password: str
    rol: str


class UsuarioResp(BaseModel):
    """Respuesta de usuario expuesta por la API.

    No incluye campos sensibles como `password`.
    """

    """Campos:
    - `id` (int): identificador del usuario.
    - `username` (str): nombre público del usuario.
    - `rol` (str): rol asignado.

    Este schema está diseñado para construirse desde instancias ORM.
    """

    # Identificador del usuario
    id: int

    # Nombre público / login
    username: str

    # Rol del usuario (ej. 'admin')
    rol: str

    # Permite crear este schema desde objetos ORM
    model_config = ConfigDict(from_attributes=True)


class LoginReq(BaseModel):
    """Payload requerido para autenticación (login)."""

    username: str
    password: str


class UsuarioUpdate(BaseModel):
    """Campos opcionales para actualizar un usuario."""

    # Campos opcionales para actualizaciones parciales
    username: str | None = None
    password: str | None = None
    rol: str | None = None
