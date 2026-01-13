"""Tests de integración para SuperAdmin y Multi-Tenancy.

Cubre:
- Autenticación de superadmin (login con credenciales .env)
- CRUD de tenants (crear, listar, obtener, actualizar, eliminar)
- Inicialización de DB de tenant
- Validaciones y errores
"""

from app.models.tenant import Tenant
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from pathlib import Path


class TestSuperAdminAuth:
    import pytest

    pytest.skip("moved to backend/tests/superadmin/", allow_module_level=True)

    def test_list_tenants_returns_array(
        self, client: TestClient, auth_headers: dict[str, str]
    ):
        """Listar tenants devuelve array."""
        resp = client.get("/api/v1/superadmin/tenants/", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)

    def test_get_tenant_by_slug(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        master_db_session: Session,
    ):
        """Obtener tenant por slug."""
        # Crear si no existe
        if (
            not master_db_session.query(Tenant)
            .filter(Tenant.slug == "get-test")
            .first()
        ):
            tenant = Tenant(
                slug="get-test", nombre="GetTest", db_url="sqlite:///get.db"
            )
            master_db_session.add(tenant)
            master_db_session.commit()

        resp = client.get("/api/v1/superadmin/tenants/get-test", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["slug"] == "get-test"

    def test_get_tenant_not_found_returns_404(
        self, client: TestClient, auth_headers: dict[str, str]
    ):
        """Obtener tenant inexistente retorna 404."""
        resp = client.get("/api/v1/superadmin/tenants/no-existe", headers=auth_headers)
        assert resp.status_code == 404

    def test_update_tenant_success(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        master_db_session: Session,
    ):
        """Actualizar tenant exitosamente."""
        # Crear si no existe
        if (
            not master_db_session.query(Tenant)
            .filter(Tenant.slug == "update-test")
            .first()
        ):
            tenant = Tenant(
                slug="update-test", nombre="Original", db_url="sqlite:///up.db"
            )
            master_db_session.add(tenant)
            master_db_session.commit()

        resp = client.patch(
            "/api/v1/superadmin/tenants/update-test",
            headers=auth_headers,
            json={"nombre": "Actualizado", "plan": "premium"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["nombre"] == "Actualizado"
        assert data["plan"] == "premium"

    def test_delete_tenant_soft_delete(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        master_db_session: Session,
    ):
        """Eliminar tenant hace soft delete (is_active=False)."""
        # Crear si no existe
        if (
            not master_db_session.query(Tenant)
            .filter(Tenant.slug == "delete-test")
            .first()
        ):
            tenant = Tenant(
                slug="delete-test", nombre="ToDelete", db_url="sqlite:///del.db"
            )
            master_db_session.add(tenant)
            master_db_session.commit()

        resp = client.delete(
            "/api/v1/superadmin/tenants/delete-test", headers=auth_headers
        )
        # 204 No Content = soft delete exitoso
        assert resp.status_code == 204


class TestTenantValidation:
    """Tests de validación de datos de tenant."""

    def test_create_tenant_invalid_slug_format(
        self, client: TestClient, auth_headers: dict[str, str]
    ):
        """Slug con caracteres inválidos retorna 422."""
        resp = client.post(
            "/api/v1/superadmin/tenants/",
            headers=auth_headers,
            json={"slug": "Invalid Slug!", "nombre": "Test"},
        )
        assert resp.status_code == 422

    def test_create_tenant_slug_too_short(
        self, client: TestClient, auth_headers: dict[str, str]
    ):
        """Slug muy corto retorna 422."""
        resp = client.post(
            "/api/v1/superadmin/tenants/",
            headers=auth_headers,
            json={"slug": "ab", "nombre": "Test"},
        )
        assert resp.status_code == 422

    def test_create_tenant_missing_required_fields(
        self, client: TestClient, auth_headers: dict[str, str]
    ):
        """Campos requeridos faltantes retornan 422."""
        resp = client.post(
            "/api/v1/superadmin/tenants/",
            headers=auth_headers,
            json={"slug": "valid-slug"},  # Falta "nombre"
        )
        assert resp.status_code == 422


class TestTenantInitDB:
    """Tests de inicialización de DB de tenant."""

    def test_init_db_creates_tables(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        master_db_session: Session,
        tmp_path: Path,
    ):
        """Init-db crea las tablas en la DB del tenant."""
        # Crear tenant con DB temporal
        temp_db = tmp_path / "init_test.db"
        db_url = f"sqlite:///{temp_db.as_posix()}"

        # Limpiar si existe
        master_db_session.query(Tenant).filter(Tenant.slug == "init-test").delete()
        master_db_session.commit()

        # Crear tenant
        resp = client.post(
            "/api/v1/superadmin/tenants/",
            headers=auth_headers,
            json={"slug": "init-test", "nombre": "Init Test", "db_url": db_url},
        )
        assert resp.status_code == 201

        # Inicializar DB
        resp = client.post(
            "/api/v1/superadmin/tenants/init-test/init-db",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert "init-test" in data["message"]

    def test_init_db_tenant_not_found(
        self, client: TestClient, auth_headers: dict[str, str]
    ):
        """Init-db en tenant inexistente retorna 404."""
        resp = client.post(
            "/api/v1/superadmin/tenants/no-existe/init-db",
            headers=auth_headers,
        )
        assert resp.status_code == 404


class TestIntegrationE2E:
    """Test de integración end-to-end del flujo completo."""

    def test_full_flow_create_tenant_and_init(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        master_db_session: Session,
        tmp_path: Path,
    ):
        """Flujo completo: login → crear tenant → init-db → verificar."""
        # 1. Login (ya tenemos token via fixture)

        # 2. Limpiar tenant si existe
        master_db_session.query(Tenant).filter(Tenant.slug == "e2e-test").delete()
        master_db_session.commit()

        # 3. Crear tenant
        temp_db = tmp_path / "e2e_test.db"
        db_url = f"sqlite:///{temp_db.as_posix()}"

        resp = client.post(
            "/api/v1/superadmin/tenants/",
            headers=auth_headers,
            json={
                "slug": "e2e-test",
                "nombre": "E2E Test Restaurant",
                "db_url": db_url,
                "plan": "premium",
                "email": "e2e@test.com",
            },
        )
        assert resp.status_code == 201
        tenant_data = resp.json()

        # 4. Verificar en lista
        resp = client.get("/api/v1/superadmin/tenants/", headers=auth_headers)
        assert resp.status_code == 200
        slugs = [t["slug"] for t in resp.json()]
        assert "e2e-test" in slugs

        # 5. Init DB
        resp = client.post(
            f"/api/v1/superadmin/tenants/{tenant_data['slug']}/init-db",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        init_data = resp.json()
        assert init_data["ok"] is True
        assert "e2e-test" in init_data["message"]

        # 6. Actualizar tenant
        resp = client.patch(
            "/api/v1/superadmin/tenants/e2e-test",
            headers=auth_headers,
            json={"nombre": "E2E Updated"},
        )
        assert resp.status_code == 200
        assert resp.json()["nombre"] == "E2E Updated"

        # 7. Desactivar tenant (204 No Content)
        resp = client.delete(
            "/api/v1/superadmin/tenants/e2e-test", headers=auth_headers
        )
        assert resp.status_code == 204

        # 8. Verificar que está desactivado
        resp = client.get("/api/v1/superadmin/tenants/e2e-test", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["is_active"] is False
