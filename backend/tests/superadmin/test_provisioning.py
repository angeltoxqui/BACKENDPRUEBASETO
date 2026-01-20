from app.models.tenant import Tenant


def test_provision_store_fallback(superadmin_client, master_db_session):
    # Ensure no tenant with slug exists
    master_db_session.query(Tenant).filter(Tenant.slug.like("tienda-test%")).delete()
    master_db_session.commit()

    payload = {
        "tenant_id": 1,
        "name": "Tienda Test",
        "plan": "basic",
        "owner_user_id": "22222222-2222-2222-2222-222222222222",
        "admin_name": "Admin Test",
        "owner_email": "owner@test.com",
    }
    resp = superadmin_client.post("/api/v1/superadmin/stores", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert "slug" in data and data["slug"].startswith("tienda-test")
    assert data["message"] and "fallback" in data["message"]
