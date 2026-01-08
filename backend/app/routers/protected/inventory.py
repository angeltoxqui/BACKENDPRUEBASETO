from typing import List

from app.database import get_db
from app.models.inventory import Insumo
from app.models.inventory import Producto
from app.models.inventory import Receta
from app.models.inventory import RecetaInsumo
from app.schemas.inventory import InsumoCreate
from app.schemas.inventory import InsumoResp
from app.schemas.inventory import ProductoCreate
from app.schemas.inventory import ProductoResp
from app.schemas.inventory import ProductoUpdate
from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from sqlalchemy.orm import Session

router = APIRouter()


@router.get("/insumos/", response_model=list[InsumoResp])
def listar_insumos(db: Session = Depends(get_db)):
    return db.query(Insumo).all()


@router.post("/insumos/", response_model=InsumoResp)
def crear_insumo(i: InsumoCreate, db: Session = Depends(get_db)):
    if db.query(Insumo).filter(Insumo.nombre == i.nombre).first():
        raise HTTPException(status_code=400, detail="Insumo existe")
    nuevo = Insumo(**i.model_dump())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


# --- PRODUCTOS ---
@router.post("/productos/", response_model=ProductoResp)
def crear_producto(p: ProductoCreate, db: Session = Depends(get_db)):
    nuevo = Producto(nombre=p.nombre, precio=p.precio, nota=p.nota)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)

    receta = Receta(producto_id=nuevo.id)
    db.add(receta)
    db.flush()  # obtiene id de receta sin cerrar la transacción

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


@router.get("/productos/", response_model=list[ProductoResp])
def listar_productos(db: Session = Depends(get_db)):
    return db.query(Producto).all()


@router.get("/productos/{producto_id}", response_model=ProductoResp)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    prod = db.query(Producto).filter(Producto.id == producto_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return prod


@router.patch("/productos/{producto_id}", response_model=ProductoResp)
def actualizar_producto(
    producto_id: int, p: ProductoUpdate, db: Session = Depends(get_db)
):
    prod = db.query(Producto).filter(Producto.id == producto_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    update_data = p.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        setattr(prod, k, v)
    db.commit()
    db.refresh(prod)
    return prod


@router.delete("/admin/productos/{id}")
def eliminar_producto(id: int, db: Session = Depends(get_db)):
    recetas_ids = [r.id for r in db.query(Receta).filter(Receta.producto_id == id)]
    if recetas_ids:
        db.query(RecetaInsumo).filter(RecetaInsumo.receta_id.in_(recetas_ids)).delete(
            synchronize_session=False
        )
    db.query(Receta).filter(Receta.producto_id == id).delete()
    db.query(Producto).filter(Producto.id == id).delete()
    db.commit()
    return {"ok": True}
