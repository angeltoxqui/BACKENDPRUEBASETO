from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from unittest.mock import patch

from backend.app.core.config import get_settings
from backend.app.core.middleware.tenant import TenantMiddleware


def _build_app() -> FastAPI:
    app = FastAPI()

    app.add_middleware(TenantMiddleware)

    @app.get("/whoami")
    def whoami(request: Request):
        return {
            "tenant_schema": getattr(request.state, "tenant_schema", None),
            "tenant_id": getattr(request.state, "tenant_id", None),
        }

    return app


# Mock tenant status validation for resolution tests — these test
# host/header resolution only, not Supabase tenants table lookup.
_mock_validate = patch.object(
    TenantMiddleware,
    "_validate_tenant_status",
    return_value=(True, None),
)


def test_resolve_tenant_by_host(monkeypatch):
    monkeypatch.setenv(
        "TENANT_HOST_MAP_JSON",
        '{"tenant-a.example.com":"tenant_000001"}',
    )
    get_settings.cache_clear()

    app = _build_app()
    with _mock_validate, TestClient(app) as client:
        resp = client.get("/whoami", headers={"Host": "tenant-a.example.com"})

    assert resp.status_code == 200
    data = resp.json()
    assert data["tenant_schema"] == "tenant_000001"
    assert data["tenant_id"] == 1


def test_resolve_tenant_by_header(monkeypatch):
    monkeypatch.setenv("TENANT_HOST_MAP_JSON", "{}")
    monkeypatch.setenv("TENANT_HEADER", "X-Tenant-Id")
    get_settings.cache_clear()

    app = _build_app()
    with _mock_validate, TestClient(app) as client:
        resp = client.get("/whoami", headers={"X-Tenant-Id": "tenant_000002"})

    assert resp.status_code == 200
    data = resp.json()
    assert data["tenant_schema"] == "tenant_000002"
    assert data["tenant_id"] == 2


def test_tenant_not_found(monkeypatch):
    monkeypatch.setenv(
        "TENANT_HOST_MAP_JSON",
        '{"tenant-a.example.com":"tenant_000001"}',
    )
    get_settings.cache_clear()

    app = _build_app()
    with TestClient(app) as client:
        resp = client.get("/whoami", headers={"Host": "unknown.example.com"})

    assert resp.status_code == 404


def test_skip_when_no_map_or_header(monkeypatch):
    monkeypatch.setenv("TENANT_HOST_MAP_JSON", "{}")
    get_settings.cache_clear()

    app = _build_app()
    with TestClient(app) as client:
        resp = client.get("/whoami")

    assert resp.status_code == 200
    assert resp.json()["tenant_schema"] is None
