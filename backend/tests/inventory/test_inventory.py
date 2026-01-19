from app.models.inventory import Insumo
from app.models.inventory import Producto
from sqlalchemy.orm import Session


def test_inventory_insumos_crud_minimal(authed_client, db_session: Session):
    # seed
    db_session.add(
        Insumo(nombre="Harina", unidad_medida="kg", costo=1.0, stock_actual=10.0)
    )
    db_session.commit()

    r = authed_client.get("/api/v1/inventory/insumos/")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert any(i["nombre"] == "Harina" for i in data)


def test_inventory_producto_get_and_patch(authed_client, db_session: Session):
    prod = Producto(nombre="Pizza", precio=10.0, nota="")
    db_session.add(prod)
    db_session.commit()
    db_session.refresh(prod)

    r = authed_client.get(f"/api/v1/inventory/productos/{prod.id}")
    assert r.status_code == 200
    assert r.json()["id"] == prod.id

    r2 = authed_client.patch(
        f"/api/v1/inventory/productos/{prod.id}",
        json={"precio": 12.5},
    )
    assert r2.status_code == 200
    assert r2.json()["precio"] == 12.5
