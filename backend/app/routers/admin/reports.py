from datetime import date

from backend.app.database import get_db
from backend.app.models.inventory import Insumo
from backend.app.models.inventory import Producto
from backend.app.models.tables import DetalleOrden
from backend.app.models.tables import Orden
from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy import desc
from sqlalchemy import func
from sqlalchemy.orm import Session

router = APIRouter(prefix="/reportes")


@router.get("/hoy")
def reporte_hoy(db: Session = Depends(get_db)):
    hoy = date.today()
    ventas = (
        db.query(Orden)
        .filter(Orden.estado == "pagada", func.date(Orden.fecha_creacion) == hoy)
        .all()
    )
    return {
        "total_dinero_ventas": sum(v.total for v in ventas),
        "total_propinas": sum(v.propina for v in ventas),
        "total_caja": sum(v.total + v.propina for v in ventas),
        "cantidad_mesas_atendidas": len(ventas),
    }


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    ranking = (
        db.query(Producto.nombre, func.sum(DetalleOrden.cantidad))
        .join(DetalleOrden)
        .group_by(Producto.id)
        .all()
    )
    ventas_hoy = (
        db.query(Orden)
        .filter(
            Orden.estado == "pagada", func.date(Orden.fecha_creacion) == date.today()
        )
        .all()
    )
    return {
        "ranking": {"labels": [r[0] for r in ranking], "data": [r[1] for r in ranking]},
        "finanzas": {
            "neto": sum(v.total for v in ventas_hoy),
            "propinas": sum(v.propina for v in ventas_hoy),
        },
    }


@router.get("/existencias")
def reporte_existencias(db: Session = Depends(get_db)):
    insumos = db.query(Insumo).all()
    return [
        {
            "nombre": i.nombre,
            "stock": i.stock_actual,
            "unidad": i.unidad_medida,
            "costo": i.costo,
        }
        for i in insumos
    ]


@router.get("/movimientos")
def reporte_movimientos(db: Session = Depends(get_db)):
    movimientos = (
        db.query(DetalleOrden.cantidad, Producto.nombre, Orden.fecha_creacion)
        .join(Orden)
        .join(Producto)
        .order_by(desc(Orden.fecha_creacion))
        .limit(50)
        .all()
    )
    return [
        {
            "fecha": m[2].strftime("%Y-%m-%d %H:%M"),
            "producto": m[1],
            "cantidad": m[0],
            "tipo": "Venta",
        }
        for m in movimientos
    ]
