from datetime import datetime

from backend.app.database import get_db
from backend.app.models.tables import Orden
from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

router = APIRouter()


@router.get("/pendientes")
def cocina(db: Session = Depends(get_db)):
    ordenes = (
        db.query(Orden)
        .filter(Orden.estado.in_(["abierta", "listo_para_entregar"]))
        .order_by(Orden.fecha_creacion.asc())
        .all()
    )
    res = []
    for o in ordenes:
        minutos = int((datetime.now() - o.fecha_creacion).total_seconds() / 60)
        items = [
            {"producto": i.producto.nombre, "cantidad": i.cantidad, "notas": i.notas}
            for i in o.items
        ]
        res.append(
            {
                "orden_id": o.id,
                "mesa": o.mesa.nombre,
                "minutos_espera": minutos,
                "estado": o.estado,
                "items": items,
            }
        )
    return res
