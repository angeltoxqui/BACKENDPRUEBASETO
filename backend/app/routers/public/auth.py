"""
app.routers.user
este modulo se encarga de definir las requests de usuaros normales
"""

from backend.app.database import get_db
from backend.app.models.users import Usuario
from backend.app.schemas.users import LoginReq
from backend.app.schemas.users import UsuarioCreate
from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException as httpexception
from fastapi import status
from sqlalchemy.orm import Session

router = APIRouter()


@router.post("/login")
def login(request: LoginReq, db: Session = Depends(get_db)):
    """
    Endpont: /users/login
    Metodo: POST
    Descripcion:

        Notas:
        - No se exponen campos sensibles (ej. `password`) en los schemas de
            respuesta. Mantener hashing y validaciones en la capa de servicios.
    Autentica un usuario con `username` y `password`.
    """
    user = (
        db.query(Usuario)
        .filter(
            Usuario.username == request.username, Usuario.password == request.password
        )
        .first()
    )
    if not user:
        raise httpexception(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales invalidas",
        )
    return {"id": user.id, "username": user.username, "rol": user.rol}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(user: UsuarioCreate, db: Session = Depends(get_db)):
    """Registro de usuario (stub).

    Notas: implementar hashing y validaciones en la capa de servicios.
    """
    raise httpexception(
        status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="register not implemented"
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout():
    """Logout (stub)."""
    return {"detail": "logout not implemented (stub)"}


@router.get("/me", status_code=status.HTTP_200_OK)
def me():
    """Obtener usuario autenticado (stub)."""
    raise httpexception(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="me endpoint not implemented",
    )
