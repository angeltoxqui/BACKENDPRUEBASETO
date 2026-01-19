from app.models.tenant import Tenant


def test_provision_store_fallback(client, auth_headers, master_db_session):
    # Ensure no tenant with slug exists
    master_db_session.query(Tenant).filter(Tenant.slug.like("tienda-test%")).delete()
    master_db_session.commit()

    payload = {"name": "Tienda Test", "plan": "basic", "owner_email": "owner@test.com"}
    resp = client.post("/api/v1/superadmin/stores", headers=auth_headers, json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert "slug" in data and data["slug"].startswith("tienda-test")
    assert data["message"] and "fallback" in data["message"]
