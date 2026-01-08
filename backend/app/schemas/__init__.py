"""Re-export de los schemas del proyecto.

Este módulo permite importar esquemas con rutas limpias, por ejemplo:
`from app.schemas import ProductoCreate`.
"""

from .inventory import (
    AgregarIngredienteReq,
    AgregarInsumoReq,
    AgregarProductoReq,
    IngredienteCreate,
    IngredienteReceta,
    IngredienteUpdate,
    InsumoCreate,
    InsumoResp,
    InsumoUpdate,
    ProductoCreate,
    ProductoResp,
    ProductoUpdate,
)
from .tables import (
    DetalleOrdenCreate,
    DetalleOrdenResp,
    MesaCreate,
    MesaResp,
    OrdenCreate,
    OrdenResp,
)
from .users import LoginReq, UsuarioCreate, UsuarioResp, UsuarioUpdate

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
