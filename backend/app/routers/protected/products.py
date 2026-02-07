"""Routers protegidos: Products.

Endpoints de productos bajo `/api/v1/products`.
"""

# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION business-operations EN supabase/functions/business-operations/
# Este router será eliminado en versión futura. Usar /api/business/products en su lugar.
# Migración: products operations → business-operations Edge Function
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026
from deprecated.database import get_db
from backend.app.models.inventory import Producto, Receta, RecetaInsumo, Insumo
from backend.app.schemas.products import ProductoCreate, ProductoResp, ProductoUpdate
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

router = APIRouter(tags=["products"])


@router.get("/")
def list_products(db: Session = Depends(get_db)):
    return db.query(Producto).all()


@router.post("/", response_model=ProductoResp)
def create_product(p: ProductoCreate, db: Session = Depends(get_db)):
    nuevo = Producto(nombre=p.nombre, precio=p.precio, nota=p.notas)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)

    receta = Receta(producto_id=nuevo.id)
    db.add(receta)
    db.flush()

    nombres_ing = []
    for ingrediente in p.ingredientes:
        insumo = db.query(Insumo).filter(Insumo.id == ingrediente.insumo_id).first()
        if insumo:
            nombres_ing.append(insumo.nombre)
        db.add(
            RecetaInsumo(
                receta_id=receta.id,
                insumo_id=ingrediente.insumo_id,
                cantidad=ingrediente.cantidad_requerida,
            )
        )

    if not nuevo.nota:
        nuevo.nota = ", ".join(nombres_ing) if nombres_ing else "Sin ingredientes base"
    db.commit()
    db.refresh(nuevo)
    return nuevo


@router.get("/{product_id}", response_model=ProductoResp)
def get_product(product_id: int, db: Session = Depends(get_db)):
    prod = db.query(Producto).filter(Producto.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return prod


@router.put("/{product_id}", response_model=ProductoResp)
def update_product(product_id: int, p: ProductoUpdate, db: Session = Depends(get_db)):
    prod = db.query(Producto).filter(Producto.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    update_data = p.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        setattr(prod, k, v)
    db.commit()
    db.refresh(prod)
    return prod


@router.delete("/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    recetas_ids = [
        r.id for r in db.query(Receta).filter(Receta.producto_id == product_id)
    ]
    if recetas_ids:
        db.query(RecetaInsumo).filter(RecetaInsumo.receta_id.in_(recetas_ids)).delete(
            synchronize_session=False
        )
    db.query(Receta).filter(Receta.producto_id == product_id).delete()
    db.query(Producto).filter(Producto.id == product_id).delete()
    db.commit()
    return {"ok": True}
