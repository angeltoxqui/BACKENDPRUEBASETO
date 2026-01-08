"""Re-export de los schemas del proyecto.

Este módulo permite importar esquemas con rutas limpias, por ejemplo:
`from app.schemas import ProductoCreate`.
"""
from .inventory import *
from .products import *
from .tables import *
from .users import *

__all__ = [
    # inventory
    "InsumoCreate",
    "InsumoResp",
    "InsumoUpdate",
    "IngredienteReceta",
    "IngredienteCreate",
    "IngredienteUpdate",
    "ProductoCreate",
    "ProductoResp",
    "ProductoUpdate",
    "AgregarInsumoReq",
    "AgregarProductoReq",
    "AgregarIngredienteReq",
    # tables
    "MesaCreate",
    "MesaResp",
    "OrdenCreate",
    "OrdenResp",
    "DetalleOrdenCreate",
    "DetalleOrdenResp",
    # users
    "UsuarioCreate",
    "UsuarioResp",
    "UsuarioUpdate",
    "LoginReq",
]
