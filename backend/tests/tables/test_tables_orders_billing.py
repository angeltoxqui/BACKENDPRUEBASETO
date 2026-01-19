from app.models.tables import Mesa
from app.models.tables import Orden
from sqlalchemy.orm import Session


def test_tables_ocupar_liberar(authed_client, db_session: Session):
    mesa = Mesa(nombre="M1", notas=None, ocupada=False)
    db_session.add(mesa)
    db_session.commit()
    db_session.refresh(mesa)

    r = authed_client.patch(f"/api/v1/tables/{mesa.id}/ocupar")
    assert r.status_code == 200

    r2 = authed_client.patch(f"/api/v1/tables/{mesa.id}/liberar")
    assert r2.status_code == 200


def test_orders_get_and_patch_estado(authed_client, db_session: Session):
    mesa = Mesa(nombre="M2", notas=None, ocupada=True)
    db_session.add(mesa)
    db_session.commit()
    db_session.refresh(mesa)

    orden = Orden(mesa_id=mesa.id, estado="abierta")
    db_session.add(orden)
    db_session.commit()
    db_session.refresh(orden)

    r = authed_client.get(f"/api/v1/orders/ordenes/{orden.id}")
    assert r.status_code == 200
    assert r.json()["orden_id"] == orden.id

    r2 = authed_client.patch(
        f"/api/v1/orders/ordenes/{orden.id}", params={"estado": "por_cobrar"}
    )
    assert r2.status_code == 200


def test_billing_summary_404_when_missing(client):
    r = client.get("/api/v1/billing/999999")
    assert r.status_code == 404
