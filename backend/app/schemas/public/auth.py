"""
Esquemas Pydantic para autenticación pública.
"""

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    """
    Esquema para solicitud de login.
    Paramethers:
    - email: Email del usuario
    - password: Contraseña del usuario
    """

    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    """
    Esquema para solicitud de registro.
    Paramethers:
    - email: Email del usuario
    - password: Contraseña del usuario
    """

    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    """
    Esquema para respuesta de autenticación.
    Paramethers:
    - message: Mensaje de estado
    - user_id: ID del usuario (opcional)
    """

    message: str
    user_id: str | None = None
