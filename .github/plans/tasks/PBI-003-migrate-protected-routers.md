# PBI-003: Migrate Public Schema Endpoints to Edge Functions

## Epic
Fase 2 - Router Migration  

## Resumen
Migrar endpoints que operan en `public` schema (superadmin, tenant management) de direct DB access a usar las Edge Functions ya implementadas y validadas.

## Estado Base (según supabase-cli-improvement-plan.md)
- ✅ **Edge Functions**: `tenant_management`, `superadmin_management` operativas
- ✅ **RPCs**: Public schema RPCs completamente implementados
- ✅ **Bruno Tests**: API collections validando Edge Functions
- ❌ **FastAPI Routers**: Aún usan direct DB access

## Scope - Public Schema Operations
### SuperAdmin Management → `superadmin_management` Edge Function
- `GET /api/v1/superadmin/tenants/` → Action `list`
- `POST /api/v1/superadmin/stores/` → `tenant_management` Edge Function Action `create`  
- `PATCH /api/v1/superadmin/stores/{id}/status` → Action `pause`/`resume`

### Tenant User Management → `tenant_user_management` Edge Function  
- `POST /api/v1/admin/users/` → Action `create`
- `GET /api/v1/admin/users/` → Action `list`
- `PATCH /api/v1/admin/users/{id}` → Action `update`
- `DELETE /api/v1/admin/users/{id}` → Action `pause`

## Technical Pattern  
### ANTES (Direct DB)
```python
@router.post("/stores")
async def create_store(data: CreateStoreRequest, db: Session = Depends(get_db), user = Depends(get_current_superadmin)):
    tenant = Tenant(name=data.name, plan=data.plan)
    db.add(tenant)
    db.commit()
    return {"tenant_id": tenant.id}
```

### DESPUÉS (Edge Function Proxy)
```python
@router.post("/stores")
async def create_store(data: CreateStoreRequest, user = Depends(get_current_superadmin)):
    """Proxy to tenant_management Edge Function"""
    return await edge_client.call_edge_function("tenant_management", {
        "action": "create",
        "store_name": data.name,
        "plan": data.plan,
        "admin_email": data.admin_email,
        "admin_name": data.admin_name
    })
```

## Acceptance Criteria
- [ ] All public schema endpoints proxy to existing Edge Functions
- [ ] Response schemas preserved (frontend compatibility)  
- [ ] SuperAdmin authentication preserved via `get_current_superadmin()` 
- [ ] Error handling maintains FastAPI patterns (HTTPException)
- [ ] No imports of SQLAlchemy models in refactored routers
- [ ] Bruno API tests pass through FastAPI proxy
- [ ] Performance: proxy adds <100ms vs direct Edge Function call

## Available Edge Functions to Use
### tenant_management Edge Function
- **Implemented Actions**: `create`, `list`, `pause`, `resume`
- **RPC Backend**: `create_store_tenant()`, `get_tenants()`, `pause_tenant()`, `resume_tenant()`
- **Validation**: ✅ Tested with Bruno API collections

### superadmin_management Edge Function  
- **Implemented Actions**: `create`, `list`, `pause`, `delete`
- **RPC Backend**: `create_superadmin()`, `get_superadmins()`, `pause_superadmin()`
- **Validation**: ✅ Tested with Bruno API collections

### tenant_user_management Edge Function
- **Implemented Actions**: `create`, `list`, `update`, `pause`
- **RPC Backend**: `create_tenant_user()`, `get_tenant_users()`, `update_tenant_user()`, `pause_tenant_user()`
- **Validation**: ✅ Tested with Bruno API collections

## Files to Modify
- `backend/app/routers/superadmin/tenants.py` → proxy to tenant_management
- `backend/app/routers/private/admin.py` → proxy to tenant_user_management  
- `backend/app/routers/superadmin/__init__.py` → update imports
- `backend/app/core/client/edge_client.py` → add helper methods
- `backend/tests/integration/test_public_schema_proxy.py` (new)

## Bruno API Collection Integration
**Verify FastAPI proxy matches existing tests:**
- `api_test/Supabase local test/superadmin management/`
- `api_test/Supabase local test/tenant management/`
- `api_test/Supabase local test/tenant users management/`

## Dependencies
- Depends on: PBI-001 (EdgeFunctionClient implementation)
- Uses: Existing Edge Functions (no new deployment needed)
- Maintains: Current auth & security patterns

## Definition of Done
- [ ] All public schema endpoints proxy to Edge Functions
- [ ] Bruno tests pass identically through FastAPI and direct Edge calls
- [ ] No SQLAlchemy imports remain in migrated routers
- [ ] Error responses match Edge Function patterns
- [ ] Performance benchmarks show acceptable overhead
- [ ] FastAPI swagger docs still functional for migrated endpoints

## Priority: High
## Effort: 13 story points  
## Assignee: Backend Team