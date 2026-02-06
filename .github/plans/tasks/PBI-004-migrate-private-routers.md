# PBI-004: Migrate Private Routers to Edge Proxies

## Epic
Fase 2 - Router Refactor

## Resumen  
Migrar routers en `backend/app/routers/private/` (admin, billing, reports, states) de direct DB access a Edge Function proxies con enfoque en gestión administrativa.

## Descripción Técnica
Los routers private manejan operaciones administrativas (user management, billing, reports, order states). Migrar a Edge Functions manteniendo security layers y audit trails.

## User Stories
- **Como** administrador de tienda
- **Quiero** que las operaciones administrativas usen la misma arquitectura segura
- **Para** tener consistencia y audit trail centralizado

## Scope - Private Routers
- ✅ `admin.py`: user/employee management → Edge Function "user_management"
- ✅ `billing.py`: billing operations → Edge Function "billing_management"  
- ✅ `reports.py`: dashboard/reports → Edge Function "reporting"
- ✅ `states.py`: order state management → Edge Function "order_management"

## Technical Pattern
```python
# BEFORE: Direct DB with Session
@router.get("/reportes/dashboard")
def dashboard(db: Session = Depends(get_db)):
    total_ventas = db.query(func.sum(Orden.total)).scalar() or 0
    # ... complex aggregation logic

# AFTER: Edge Function proxy
@router.get("/reportes/dashboard")  
async def dashboard(tenant: str = Depends(get_tenant_id)):
    return await call_edge_function("reporting", {
        "action": "dashboard_summary",
        "tenant": tenant,
        "date_range": "today"
    })
```

## Acceptance Criteria
- [ ] All endpoints in private/ call Edge Functions
- [ ] Admin authentication preserved (get_current_admin dependency)
- [ ] Response schemas maintained for frontend compatibility
- [ ] Complex aggregation logic migrated to Edge Functions
- [ ] Audit trails preserved (who did what when)
- [ ] Error handling consistent with protected layer
- [ ] Helper functions reuse edge_client infrastructure

## Files to Modify
- `backend/app/routers/private/admin.py` → migrate to edge proxy
- `backend/app/routers/private/billing.py` → migrate to edge proxy
- `backend/app/routers/private/reports.py` → migrate to edge proxy
- `backend/app/routers/private/states.py` → migrate to edge proxy
- `backend/app/routers/private/__init__.py` → update imports
- `backend/tests/integration/test_private_edge_proxy.py` (new)

## Edge Functions Required
- `user_management` (admin operations)
- `billing_management` (billing/payments)
- `reporting` (dashboard/reports)
- `order_management` (state transitions) - shared with protected

## Security Considerations
- Admin role validation preserved in FastAPI layer
- Edge Functions receive validated admin context
- Audit logging enhanced for administrative operations
- Rate limiting for sensitive operations

## Dependencies
- Depends on: PBI-006 (Create Admin Edge Functions)  
- Related to: PBI-003 (Protected routers migration pattern)

## Definition of Done
- [ ] All private routers proxy to Edge Functions
- [ ] Admin authentication/authorization preserved
- [ ] Audit trails functional for all admin operations  
- [ ] Complex report queries work correctly
- [ ] Performance acceptable for dashboard/reports
- [ ] No SQLAlchemy imports in private layer

## Priority: High
## Effort: 8 story points
## Assignee: Backend Team