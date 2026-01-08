def test_login_invalid_credentials_returns_401(client):
    r = client.post(
        "/api/v1/auth/login",
        json={"username": "nope", "password": "nope"},  # pragma: allowlist secret
    )
    assert r.status_code == 401


def test_register_stub_returns_501(client):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "username": "demo",
            "password": "demo-password",  # pragma: allowlist secret
            "rol": "cajero",
        },
    )
    assert r.status_code == 501


def test_me_stub_returns_501(client):
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 501


def test_logout_stub_returns_200(client):
    r = client.post("/api/v1/auth/logout")
    assert r.status_code == 200
