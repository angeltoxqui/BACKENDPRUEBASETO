from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    # para que se usa esta clase?
    """
    Docstring para Base
    este es recomendado por al documetnacion
    esta clase permite que SQLAlchemy
    mapee lasclases a las tablas.
    Todas las entidades deben heredarla para que ORM
    las reconozca
    """
    pass
