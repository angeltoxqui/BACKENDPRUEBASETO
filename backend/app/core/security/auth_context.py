"""
Validation helpers para asegurar consistencia entre superadmin y tenant operations.

Este módulo previene confusiones comunes entre:
- Superadmin (global, multi-tenant)
- Tenant admin/owner (específico a un tenant)
"""

from typing import Dict, Any, Optional
from fastapi import HTTPException, Request


class AuthContextValidator:
    """
    Validador de contexto de autenticación para prevenir errores de scope.
    """

    @staticmethod
    def validate_superadmin_context(user: Dict[str, Any], request: Request):
        """
        Valida que el contexto sea válido para operaciones de superadmin.

        Superadmin rules:
        - No debe tener X-Tenant-ID header
        - Debe tener role/permission de superadmin
        - Opera a nivel global/multi-tenant

        Args:
            user: Usuario actual del token JWT
            request: Request HTTP

        Raises:
            HTTPException: Si el contexto no es válido para superadmin
        """
        # Superadmin NO debe tener tenant context
        tenant_id = request.headers.get("X-Tenant-ID")
        if tenant_id:
            raise HTTPException(
                status_code=400,
                detail="Superadmin operations cannot include X-Tenant-ID header",
            )

        # Validar que el usuario tenga permisos de superadmin
        user_role = user.get("role", "")
        if user_role != "superadmin":
            raise HTTPException(
                status_code=403, detail="Operation requires superadmin privileges"
            )

    @staticmethod
    def validate_tenant_context(
        user: Dict[str, Any], request: Request, required_tenant: Optional[str] = None
    ):
        """
        Valida que el contexto sea válido para operaciones de tenant.

        Tenant rules:
        - DEBE tener X-Tenant-ID header
        - Usuario debe pertenecer al tenant
        - Scope limitado al tenant específico

        Args:
            user: Usuario actual del token JWT
            request: Request HTTP
            required_tenant: Tenant ID requerido (opcional)

        Returns:
            str: Tenant ID validado

        Raises:
            HTTPException: Si el contexto no es válido para tenant operations
        """
        # Tenant operations REQUIEREN X-Tenant-ID
        tenant_id = request.headers.get("X-Tenant-ID")
        if not tenant_id:
            raise HTTPException(
                status_code=400, detail="Tenant operations require X-Tenant-ID header"
            )

        # Si se especifica un tenant requerido, validar match
        if required_tenant and tenant_id != required_tenant:
            raise HTTPException(
                status_code=400,
                detail=f"X-Tenant-ID mismatch: expected {required_tenant}, got {tenant_id}",
            )

        # TODO: Validar que el usuario pertenezca al tenant
        # Esto se implementaría consultando public.tenant_users

        return tenant_id


class PayloadBuilder:
    """
    Builder para construir payloads consistentes para Edge Functions.
    """

    @staticmethod
    def build_superadmin_payload(
        action: str, user_id: str, data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Construye payload para operaciones de superadmin (sin tenant context).

        Args:
            action: Acción a ejecutar
            user_id: ID del superadmin
            data: Datos adicionales

        Returns:
            Payload para Edge Function
        """
        payload = {"action": action, "user_id": user_id}

        if data:
            payload.update(data)

        return payload

    @staticmethod
    def build_tenant_payload(
        action: str, tenant_id: str, user_id: str, data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Construye payload para operaciones de tenant (con tenant context).

        Args:
            action: Acción a ejecutar
            tenant_id: ID del tenant
            user_id: ID del usuario
            data: Datos adicionales

        Returns:
            Payload para Edge Function
        """
        payload = {"action": action, "tenant": tenant_id, "user_id": user_id}

        if data:
            payload.update(data)

        return payload


# Helper functions para uso directo en routers
def ensure_superadmin_context(user: Dict[str, Any], request: Request):
    """
    Shortcut para validar contexto de superadmin.

    Args:
        user: Usuario actual del token JWT
        request: Request HTTP
    """
    AuthContextValidator.validate_superadmin_context(user, request)


def ensure_tenant_context(
    user: Dict[str, Any], request: Request, required_tenant: Optional[str] = None
) -> str:
    """
    Shortcut para validar contexto de tenant.

    Args:
        user: Usuario actual del token JWT
        request: Request HTTP
        required_tenant: Tenant ID requerido (opcional)

    Returns:
        str: Tenant ID validado

    Raises:
        HTTPException: Si el contexto no es válido para tenant operations
    """
    return AuthContextValidator.validate_tenant_context(user, request, required_tenant)
