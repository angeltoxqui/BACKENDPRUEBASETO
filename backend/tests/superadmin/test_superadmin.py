"""Tests de integración para SuperAdmin y Multi-Tenancy.

Cubre:
- Autenticación de superadmin (login con credenciales .env)
- CRUD de tenants (crear, listar, obtener, actualizar, eliminar)
- Inicialización de DB de tenant
- Validaciones y errores
"""

from app.models.tenant import Tenant
from sqlalchemy.orm import Session


class TestSuperAdminAuth:
    """Tests de autenticación de SuperAdmin."""

    def test_login_with_env_credentials_returns_token(self, client):
        """Login con credenciales de .env devuelve token JWT."""
        resp = client.post(
            "/api/v1/superadmin/auth/login",
            json={
                "username": "testadmin",
                "password": "testpass123",  # pragma: allowlist secret
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["username"] == "testadmin"

    def test_login_invalid_credentials_returns_401(self, client):
        """Login con credenciales incorrectas devuelve 401."""
        resp = client.post(
            "/api/v1/superadmin/auth/login",
            json={"username": "wrong", "password": "wrong"},  # pragma: allowlist secret
        )
        assert resp.status_code == 401

    def test_protected_endpoint_without_token_returns_401(self, client):
        """Endpoint protegido sin token devuelve 401 (Not authenticated)."""
        resp = client.get("/api/v1/superadmin/tenants/")
        assert resp.status_code == 401

    def test_protected_endpoint_with_invalid_token_returns_401(self, client):
        """Endpoint protegido con token inválido devuelve 401."""
        resp = client.get(
            "/api/v1/superadmin/tenants/",
            headers={"Authorization": "Bearer invalid-token"},
        )
        assert resp.status_code == 401


class TestTenantCRUD:
    """Tests de CRUD de Tenants."""

    def test_create_tenant_success(
        self, client, auth_headers, master_db_session: Session
    ):
        """Crear tenant con datos válidos retorna 201."""
        # Limpiar tenant si existe
        master_db_session.query(Tenant).filter(Tenant.slug == "test-tenant").delete()
        master_db_session.commit()

        resp = client.post(
            "/api/v1/superadmin/tenants/",
            headers=auth_headers,
            json={
                "slug": "test-tenant",
                "nombre": "Restaurante Test",
                "plan": "basic",
                "email": "test@example.com",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["slug"] == "test-tenant"
        assert data["nombre"] == "Restaurante Test"
        assert data["is_active"] is True
        assert "db_url" in data  # Auto-generado

    # ... el resto de tests se mantienen en archivo original para brevedad
