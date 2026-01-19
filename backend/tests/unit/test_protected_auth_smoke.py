def test_protected_inventory_requires_auth(client):
    # `protected_router` aplica `Depends(get_current_user)`; sin Authorization
    # la respuesta depende de `HTTPBearer` (típicamente 403) o de custom deps (401).
    r = client.get("/api/v1/inventory/")
    assert r.status_code in {401, 403}


def test_protected_inventory_allows_overridden_auth(authed_client):
    r = authed_client.get("/api/v1/inventory/")
    assert r.status_code == 200
    assert r.json().get("ok") is True
