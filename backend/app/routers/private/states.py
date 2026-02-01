from backend.app.database import get_db
from backend.app.models.tables import Orden
from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from sqlalchemy.orm import Session

router = APIRouter(prefix="/ordenes")


@router.post("/{orden_id}/marcar_listo")
def marcar_listo(orden_id: int, db: Session = Depends(get_db)):
    updated = (
        db.query(Orden)
        .filter(Orden.id == orden_id, Orden.estado != "pagada")
        .update({"estado": "listo_para_entregar"})
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Orden no encontrada"
        )
    db.commit()
    return {"ok": True}


@router.post("/{orden_id}/entregar_mesa")
def entregar_mesa(orden_id: int, db: Session = Depends(get_db)):
    updated = (
        db.query(Orden)
        .filter(Orden.id == orden_id, Orden.estado != "pagada")
        .update({"estado": "entregada"})
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Orden no encontrada"
        )
    db.commit()
    return {"ok": True}


@router.post("/{orden_id}/solicitar_cuenta")
def pedir_cuenta(orden_id: int, db: Session = Depends(get_db)):
    updated = (
        db.query(Orden)
        .filter(Orden.id == orden_id, Orden.estado != "pagada")
        .update({"estado": "por_cobrar"})
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Orden no encontrada"
        )
    db.commit()
    return {"ok": True}
