"""
# `app.routers.internal.admin` is a module responsible for defining the requests related to normal
# users within the application. It contains endpoints for creating, listing, and deleting users. The
# module handles operations such as creating a new user, listing all users, and deleting a user based
# on certain conditions.
"""
from typing import List

from app.database import get_db
from app.models.users import Usuario
from app.schemas.users import UsuarioCreate
from app.schemas.users import UsuarioResp
from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException as httpexception
from fastapi import status
from sqlalchemy.orm import Session

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/users/", response_model=UsuarioResp)
def create_user(user: UsuarioCreate, db: Session = Depends(get_db)):
    """
    This Python function creates a new user if the username provided is not already in use in the
    database.

    :param user: The `user` parameter in the `create_user` function is of type `UsuarioCreate`, which
    likely represents the data needed to create a new user. It seems to contain information such as the
    username of the user
    :type user: UsuarioCreate
    :param db: The `db` parameter in the `create_user` function is of type `Session`, which is likely
    referring to a database session object. This object is used to interact with the database and
    perform operations such as querying, adding, committing, and refreshing data
    :type db: Session
    :return: The function `create_user` is returning the newly created user object (`usuario_nuevo`)
    after it has been added to the database and committed.
    """

    if db.query(Usuario).filter(Usuario.username == user.username).first():
        raise httpexception(status.HTTP_400_BAD_REQUEST, detail="Usuario en uso")
    usuario_nuevo: Usuario = Usuario(**user.model_dump())
    db.add(usuario_nuevo)
    db.commit()
    db.refresh(usuario_nuevo)
    return usuario_nuevo


@router.get("/users/", response_model=list[UsuarioResp])
def list_users(db: Session = Depends(get_db)):
    """
    The function `list_users` retrieves all users from the database using SQLAlchemy.

    :param db: The `db` parameter in the `list_users` function is of type `Session` and is provided by
    the `Depends` function with the `get_db` function as an argument. This function is likely part of a
    FastAPI application where `Session` represents a database session. The function
    :type db: Session
    :return: The function `list_users` is returning all the records of the `Usuario` model from the
    database `db`.
    """

    return db.query(Usuario).all()


@router.delete("/users/{id}")
def delete_user(id: int, db: Session = Depends(get_db)):
    """
    This function deletes a user from the database if the user exists and is not an admin.

    :param id: The `id` parameter in the `delete_user` function is an integer that represents the unique
    identifier of the user that you want to delete from the database
    :type id: int
    :param db: The `db` parameter in the `delete_user` function is a SQLAlchemy Session object. This
    object represents a connection to the database and allows you to interact with the database by
    executing queries and committing transactions. In this function, the `db` parameter is used to query
    the database for a user with
    :type db: Session
    :return: The function `delete_user` returns a dictionary with a key "ok" set to True if the user
    with the specified `id` was successfully deleted from the database.
    """
    user = db.query(Usuario).filter(Usuario.id == id).first()

    # revisar esta condicional y quienes pueden elimnar
    if user and user.username not in ["admin"]:
        db.delete(user)
        db.commit()
    return {"ok": True}
