"""Routers protegidos: Tables.

Incluye endpoints de mesas bajo `/api/v1/tables`.
"""

# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION business-operations EN supabase/functions/business-operations/
# Este router será eliminado en versión futura. Usar /api/business/tables en su lugar.
# Migración: tables operations → business-operations Edge Function
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

from deprecated.database import get_db
from backend.app.models.tables import Mesa, Orden
from backend.app.schemas.tables import MesaCreate
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

router = APIRouter(tags=["tables"])


@router.post("/")
def crear_mesa(m: MesaCreate, db: Session = Depends(get_db)):
    nuevo = Mesa(nombre=m.nombre, notas=m.notas)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


@router.get("/")
def ver_mesas(db: Session = Depends(get_db)):
    mesas = db.query(Mesa).all()
    res = []
    for m in mesas:
        estado = "libre"
        if m.ocupada:
            orden = (
                db.query(Orden)
                .filter(Orden.mesa_id == m.id, Orden.estado != "pagada")
                .first()
            )
            if orden:
                estado = orden.estado
        res.append(
            {
                "id": m.id,
                "nombre": m.nombre,
                "ocupada": m.ocupada,
                "estado_visual": estado,
            }
        )
    return res


@router.patch("/{mesa_id}/ocupar")
def ocupar_mesa(mesa_id: int, db: Session = Depends(get_db)):
    mesa = db.query(Mesa).filter(Mesa.id == mesa_id).first()
    if not mesa:
        return {"ok": False, "detail": "Mesa no encontrada"}
    mesa.ocupada = True
    db.commit()
    return {"ok": True, "mesa_id": mesa.id}


@router.patch("/{mesa_id}/liberar")
def liberar_mesa(mesa_id: int, db: Session = Depends(get_db)):
    mesa = db.query(Mesa).filter(Mesa.id == mesa_id).first()
    if not mesa:
        return {"ok": False, "detail": "Mesa no encontrada"}
    mesa.ocupada = False
    db.commit()
    return {"ok": True, "mesa_id": mesa.id}
