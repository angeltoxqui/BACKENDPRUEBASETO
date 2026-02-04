"""
Response helpers para tests que reutilizan la arquitectura modular existente.
Centraliza validaciones HTTP y reutiliza request_management.py.
"""

from typing import Dict, List, Optional
from fastapi.testclient import TestClient
from httpx import Response


def assert_ok(response: Response) -> Dict:
    """
    Valida respuesta 2xx y retorna JSON data.
    Reutiliza arquitectura modular para manejo consistente.

    Args:
        response: Response object de httpx/TestClient

    Returns:
        Dict: response.json() data

    Raises:
        AssertionError: si status no es 2xx o JSON inválido
    """
    assert 200 <= response.status_code < 300, (
        f"Expected 2xx status, got {response.status_code}: {response.text}"
    )

    try:
        return response.json()
    except ValueError as e:
        raise AssertionError(f"Invalid JSON response: {e}. Text: {response.text}")


def assert_auth_required(response: Response) -> None:
    """
    Valida que la respuesta requiera autenticación (401/403).

    Args:
        response: Response object

    Raises:
        AssertionError: si status no es 401 o 403
    """
    assert response.status_code in [
        401,
        403,
    ], f"Expected auth error (401/403), got {response.status_code}: {response.text}"


def assert_client_error(
    response: Response, expected_codes: Optional[List[int]] = None
) -> Dict:
    """
    Valida respuesta 4xx y opcionalmente códigos específicos.

    Args:
        response: Response object
        expected_codes: Lista de códigos esperados (default: cualquier 4xx)

    Returns:
        Dict: response.json() si disponible, sino {"detail": "response.text"}

    Raises:
        AssertionError: si status no está en rango esperado
    """
    if expected_codes:
        assert response.status_code in expected_codes, (
            f"Expected {expected_codes}, got {response.status_code}: {response.text}"
        )
    else:
        assert 400 <= response.status_code < 500, (
            f"Expected 4xx status, got {response.status_code}: {response.text}"
        )

    try:
        return response.json()
    except ValueError:
        return {"detail": response.text}


def assert_server_error(response: Response) -> Dict:
    """
    Valida respuesta 5xx.

    Args:
        response: Response object

    Returns:
        Dict: response.json() si disponible, sino {"detail": "response.text"}
    """
    assert 500 <= response.status_code < 600, (
        f"Expected 5xx status, got {response.status_code}: {response.text}"
    )

    try:
        return response.json()
    except ValueError:
        return {"detail": response.text}


def get_test_auth_headers(
    tenant_id: Optional[str] = None, role: str = "admin"
) -> Dict[str, str]:
    """
    Genera headers de test reutilizando request_management.py.
    Combina service auth headers con tenant headers cuando necesario.

    Args:
        tenant_id: ID del tenant (opcional, para operaciones tenant-specific)
        role: Rol del usuario para el token mock

    Returns:
        Dict[str, str]: Headers HTTP para tests
    """
    # Reutilizar get_service_auth_headers de request_management
    # TODO: Importar correctamente para evitar ciclos
    from backend.app.core.client.request_management import get_service_auth_headers

    headers = get_service_auth_headers()

    # Añadir tenant header si es necesario
    if tenant_id:
        headers["X-Tenant-ID"] = tenant_id

    # Mock role info (en tests reales se generaría JWT válido)
    headers["X-Test-Role"] = role

    return headers


def build_test_payload(
    action: str, data: Optional[Dict] = None, **kwargs
) -> Dict[str, any]:
    """
    Construye payload estándar para tests.
    Reutiliza patrones de auth_context.PayloadBuilder.

    Args:
        action: Acción a ejecutar
        data: Datos adicionales
        **kwargs: Parámetros adicionales (tenant_id, user_id, etc.)

    Returns:
        Dict: Payload construido
    """
    payload = {
        "action": action,
        "timestamp": "2026-02-03T10:00:00Z",  # Mock timestamp para tests
        **kwargs,
    }

    if data:
        payload["data"] = data

    return payload


def get_test_client_with_headers(
    tenant_id: Optional[str] = None, role: str = "admin"
) -> tuple[TestClient, Dict[str, str]]:
    """
    Obtiene TestClient configurado con headers de test.
    Reutiliza arquitectura de request_management para consistency.

    Args:
        tenant_id: ID del tenant para headers
        role: Rol para headers mock

    Returns:
        Tuple[TestClient, Dict[str, str]]: Cliente y headers configurados
    """
    from backend.main import app

    client = TestClient(app)
    headers = get_test_auth_headers(tenant_id=tenant_id, role=role)

    return client, headers


def assert_edge_response_structure(
    response_data: Dict, expected_keys: Optional[List[str]] = None
) -> None:
    """
    Valida estructura estándar de respuesta de Edge Functions.

    Args:
        response_data: Data de la respuesta
        expected_keys: Claves esperadas en la respuesta

    Raises:
        AssertionError: si estructura no es válida
    """
    assert isinstance(response_data, dict), (
        f"Expected dict response, got {type(response_data)}"
    )

    if expected_keys:
        for key in expected_keys:
            assert key in response_data, (
                f"Missing expected key '{key}' in response: {response_data.keys()}"
            )


__all__ = [
    "assert_ok",
    "assert_auth_required",
    "assert_client_error",
    "assert_server_error",
    "get_test_auth_headers",
    "build_test_payload",
    "get_test_client_with_headers",
    "assert_edge_response_structure",
]
