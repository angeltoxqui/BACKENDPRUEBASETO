"""Routers protegidos: Orders.

Incluye endpoints de órdenes bajo `/api/v1/orders`.
"""

# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION business-operations EN supabase/functions/business-operations/
# Este router será eliminado en versión futura. Usar /api/business/orders en su lugar.
# Migración: orders operations → business-operations Edge Function
# Integración con billing: orders can trigger invoice generation via billing-operations
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

from decimal import Decimal

from deprecated.database import get_db
from backend.app.models.inventory import Producto
from backend.app.models.tables import DetalleOrden, Mesa, Orden
from backend.app.schemas.inventory import AgregarProductoReq
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

router = APIRouter(tags=["orders"])


@router.get("/")
def orders_root():
    return {"ok": True}


@router.post("/ordenes/abrir/{mesa_id}")
def abrir_orden(mesa_id: int, db: Session = Depends(get_db)):
    mesa = db.query(Mesa).filter(Mesa.id == mesa_id).first()
    if not mesa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mesa no encontrada"
        )
    if mesa.ocupada:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Mesa ocupada"
        )
    nueva = Orden(mesa_id=mesa_id, estado="abierta")
    db.add(nueva)
    mesa.ocupada = True
    db.commit()
    db.refresh(nueva)
    return {"ok": True, "orden_id": nueva.id}


@router.get("/ordenes/mesa/{mesa_id}/activa")
def obtener_orden(mesa_id: int, db: Session = Depends(get_db)):
    orden = (
        db.query(Orden)
        .filter(Orden.mesa_id == mesa_id, Orden.estado != "pagada")
        .first()
    )
    if not orden:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No hay orden activa"
        )
    items = [
        {
            "item_id": i.id,
            "producto": i.producto.nombre,
            "cantidad": i.cantidad,
            "precio": float(i.producto.precio),
            "notas": i.notas,
        }
        for i in orden.items
    ]
    return {"orden_id": orden.id, "total": float(orden.total), "items": items}


@router.post("/ordenes/{orden_id}/agregar")
def agregar_producto(
    orden_id: int, r: AgregarProductoReq, db: Session = Depends(get_db)
):
    orden = db.query(Orden).filter(Orden.id == orden_id).first()
    if not orden:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Orden no encontrada"
        )
    if orden.estado == "entregada":
        orden.estado = "abierta"  # Reactivar para cocina si agregan postre

    prod = db.query(Producto).filter(Producto.id == r.producto_id).first()
    if not prod:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado"
        )

    orden.total = (orden.total or Decimal("0")) + (prod.precio * r.cantidad)
    db.add(
        DetalleOrden(
            orden_id=orden_id,
            producto_id=r.producto_id,
            cantidad=r.cantidad,
            notas=r.notas,
        )
    )
    db.commit()
    return {"ok": True}


@router.delete("/ordenes/items/{item_id}")
def eliminar_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(DetalleOrden).filter(DetalleOrden.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item no encontrado"
        )
    item.orden.total = (item.orden.total or Decimal("0")) - (
        item.producto.precio * item.cantidad
    )
    db.delete(item)
    db.commit()
    return {"ok": True}


@router.post("/ordenes/{orden_id}/cancelar")
def cancelar_orden(orden_id: int, db: Session = Depends(get_db)):
    orden = db.query(Orden).filter(Orden.id == orden_id).first()
    if not orden or orden.estado == "pagada":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Error cancelando"
        )
    orden.mesa.ocupada = False
    db.delete(orden)
    db.commit()
    return {"ok": True}


@router.get("/ordenes/{orden_id}")
def obtener_orden_por_id(orden_id: int, db: Session = Depends(get_db)):
    orden = db.query(Orden).filter(Orden.id == orden_id).first()
    if not orden:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Orden no encontrada"
        )
    items = [
        {
            "item_id": i.id,
            "producto": i.producto.nombre,
            "cantidad": i.cantidad,
            "precio": float(i.producto.precio),
            "notas": i.notas,
        }
        for i in orden.items
    ]
    return {
        "orden_id": orden.id,
        "estado": orden.estado,
        "total": float(orden.total or 0),
        "items": items,
    }


@router.patch("/ordenes/{orden_id}")
def actualizar_orden(
    orden_id: int, estado: str | None = None, db: Session = Depends(get_db)
):
    """Actualizar campos simples de la orden (estado).

    Para cambios complejos en items usar endpoints específicos.
    """
    orden = db.query(Orden).filter(Orden.id == orden_id).first()
    if not orden:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Orden no encontrada"
        )
    if estado:
        orden.estado = estado
    db.commit()
    return {"ok": True, "orden_id": orden.id}
