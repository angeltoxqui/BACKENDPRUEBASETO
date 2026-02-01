from decimal import Decimal

from backend.app.database import get_db
from backend.app.models.tables import Orden
from backend.app.models.users import Cliente
from backend.app.schemas.pay import PagoReq
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

router = APIRouter(prefix="/billing")

BAD_REQUEST = status.HTTP_400_BAD_REQUEST


@router.post("/orders/{order_id}/pay")
def pay_order(order_id: int, data: PagoReq, db: Session = Depends(get_db)):
    order = db.query(Orden).filter(Orden.id == order_id).first()
    if order is None or order.estado == "pagada":
        raise HTTPException(BAD_REQUEST, "Orden invalida")

    # 1. Gestionar Cliente (si se envía)
    if data.cliente_doc:
        cliente = (
            db.query(Cliente).filter(Cliente.documento == data.cliente_doc).first()
        )
        if not cliente:
            cliente = Cliente(
                documento=data.cliente_doc,
                nombre=data.cliente_nombre or "Consumidor Final",
                email=data.cliente_email,
                telefono=data.cliente_tel,
            )
            db.add(cliente)
            db.commit()
            db.refresh(cliente)
        order.cliente_id = cliente.id

    # 2. Inventario: descontar insumos por receta
    for item in order.items:
        receta = item.producto.recetes
        if not receta:
            continue
        for receta_insumo in receta.items:
            receta_insumo.insumo.stock_actual -= receta_insumo.cantidad * item.cantidad

    # 3. Cerrar orden
    order.propina = Decimal(str(data.propina))
    order.tipo_pago = data.metodo_pago
    order.es_factura_electronica = data.factura_electronica
    order.estado = "pagada"
    order.mesa.ocupada = False
    db.commit()
    return {"ok": True}


@router.get("/{order_id}")
def billing_summary(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Orden).filter(Orden.id == order_id).first()
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Orden no encontrada")
    items = [
        {
            "item_id": i.id,
            "producto": i.producto.nombre,
            "cantidad": i.cantidad,
            "precio": float(i.producto.precio),
        }
        for i in order.items
    ]
    return {
        "orden_id": order.id,
        "cliente_id": order.cliente_id,
        "total": float(order.total or 0),
        "items": items,
        "estado": order.estado,
    }
