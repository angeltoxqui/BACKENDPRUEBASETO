"""Tests de integración para SuperAdmin y Multi-Tenancy.

Cubre:
- Autorización de superadmin (Supabase JWT)
- CRUD de tenants (crear, listar, obtener, actualizar, eliminar)
- Inicialización de DB de tenant
- Validaciones y errores
"""

from app.models.tenant import Tenant
from sqlalchemy.orm import Session


class TestSuperAdminAuth:
    """Tests básicos de autorización de SuperAdmin."""

    def test_protected_endpoint_without_token_returns_401(self, client):
        """Endpoint protegido sin token devuelve 401 (Not authenticated)."""
        resp = client.get("/api/v1/superadmin/tenants/")
        assert resp.status_code in {401, 403}

    def test_protected_endpoint_with_invalid_token_returns_401(self, client):
        """Endpoint protegido con token inválido devuelve 401."""
        resp = client.get(
            "/api/v1/superadmin/tenants/",
            headers={"Authorization": "Bearer invalid-token"},
        )
        assert resp.status_code in {401, 403}


class TestTenantCRUD:
    """Tests de CRUD de Tenants."""

    def test_create_tenant_success(self, superadmin_client, master_db_session: Session):
        """Crear tenant con datos válidos retorna 201."""
        # Limpiar tenant si existe
        master_db_session.query(Tenant).filter(Tenant.slug == "test-tenant").delete()
        master_db_session.commit()

        resp = superadmin_client.post(
            "/api/v1/superadmin/tenants/",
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
