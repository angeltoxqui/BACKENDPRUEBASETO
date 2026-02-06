# PBI-006: Integration Tests FastAPI ↔ Edge Functions  

## Epic
Fase 3 - Edge Functions Expansion

## Resumen
Crear suite de tests de integración reutilizable que valide que los proxies FastAPI produzcan exactamente las mismas respuestas que las Edge Functions directas, usando funciones helper compartidas.

## Descripción Técnica
Implementar test utilities que permitan verificar compatibilidad entre FastAPI router responses y Edge Function direct calls, con enfoque en reutilización de código y fixtures compartidas.

## User Stories
- **Como** desarrollador  
- **Quiero** tests automatizados que validen la migración FastAPI → Edge Functions
- **Para** garantizar que no se rompa compatibilidad de API durante la transición

## Test Strategy
### Test Utilities Reutilizables
```python
# backend/tests/utils/test_helpers.py
def get_auth_headers(tenant_id: str, role: str = "admin") -> dict:
    """Headers estándar para autenticación con tenant token"""
    
def get_edge_payload(action: str, tenant: str, data: dict = None) -> dict:
    """Payload estándar para Edge Functions"""
    
async def assert_fastapi_edge_match(
    fastapi_endpoint: str,
    edge_function: str, 
    edge_payload: dict,
    headers: dict = None
):
    """Verificar que FastAPI proxy = Edge Function direct call"""

# backend/tests/utils/tenant_fixtures.py  
@pytest.fixture
def mock_tenant_data():
    """Datos de tenant para tests"""
    return {
        "tenant_id": "tenant_000001",
        "schema_name": "tenant_000001", 
        "domain": "tenant-000001.example.com"
    }

@pytest.fixture
def auth_token(mock_tenant_data):
    """JWT token válido para tests"""
    
@pytest.fixture
def tenant_cookie(mock_tenant_data):
    """Tenant token cookie para tests"""
```

### Integration Test Cases
```python
# backend/tests/integration/test_edge_integration.py
async def test_inventory_operations_match():
    """Verify inventory CRUD FastAPI = Edge Function"""
    
async def test_product_operations_match():
    """Verify product CRUD FastAPI = Edge Function"""
    
async def test_order_lifecycle_match():
    """Verify order flow FastAPI = Edge Function"""
    
async def test_error_handling_consistency():
    """Verify error responses match between FastAPI and Edge"""
```

## Acceptance Criteria
- [ ] Test utilities creadas en `backend/tests/utils/`
- [ ] Fixtures reutilizables para auth, tenants, data setup
- [ ] Helper function `assert_fastapi_edge_match` implementada
- [ ] Tests para todos los endpoints migrados (protected + private)
- [ ] Error case testing: 400, 404, 403, 500 responses match
- [ ] Performance comparison: FastAPI vs Edge Function latency
- [ ] Data consistency: same input → same output verification
- [ ] Headers reuse: standard auth/tenant headers across tests

## Test Coverage Matrix
| Router | FastAPI Endpoint | Edge Function | Test Status |
|--------|-----------------|---------------|-------------|
| inventory | GET /insumos/ | business_operations | ✅ |
| inventory | POST /insumos/ | business_operations | ✅ |
| products | GET /productos/ | business_operations | ✅ |
| orders | POST /ordenes/abrir | order_management | ✅ |
| tables | GET /mesas/ | table_management | ✅ |
| reports | GET /dashboard | reporting | ✅ |

## Files to Create/Modify
- `backend/tests/utils/test_helpers.py` (new - shared test functions)
- `backend/tests/utils/tenant_fixtures.py` (new - shared fixtures)
- `backend/tests/integration/test_edge_integration.py` (new)
- `backend/tests/integration/test_protected_edge.py` (new)
- `backend/tests/integration/test_private_edge.py` (new)
- Update existing tests to use shared utilities

## Dependencies
- Depends on: PBI-003 (Protected router migration)
- Depends on: PBI-005 (Business operations Edge Function)
- Enables: Confident deployment of Edge Function architecture

## Code Reuse Enhancement
Before (duplicated):
```python
# In multiple test files
headers = {"Authorization": f"Bearer {token}", "X-Tenant-ID": "tenant_000001"}
payload = {"action": "list_items", "tenant": "tenant_000001"}
```

After (reusable):
```python
# Use shared helpers
headers = get_auth_headers("tenant_000001", "admin")  
payload = get_edge_payload("list_items", "tenant_000001")
```

## Definition of Done  
- [ ] All migrated endpoints have integration tests
- [ ] Test utilities provide 90% code reuse across test files
- [ ] CI pipeline runs integration tests on each PR
- [ ] Performance benchmarks show Edge Functions within 200ms of FastAPI
- [ ] Error handling consistency verified across all endpoints
- [ ] Documentation updated with testing patterns and examples

## Priority: Medium
## Effort: 5 story points
## Assignee: Backend Team