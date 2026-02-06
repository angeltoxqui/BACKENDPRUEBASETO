# PBI-005: Create Tenant-Specific Edge Functions 

## Epic
Fase 2 - Router Migration (Tenant Operations)

## Resumen
Crear nuevas Edge Functions para operaciones tenant-specific (inventory, orders, tables) que requieren `search_path` por tenant schema, basándose en la infraestructura ya exitosa de las 5 Edge Functions públicas.

## Estado Base
- ✅ **Public Schema**: 5 Edge Functions operativas + 25 RPCs
- ✅ **Tenant Infrastructure**: `apply_tenant_template()` RPC crea schemas completos  
- ✅ **CLI Workflow**: Deployment y testing establecido
- ❌ **Tenant Operations**: Inventory, orders, tables aún sin Edge Functions

## Descripción Técnica  
Necesitamos Edge Functions que trabajen dentro de tenant schemas específicos usando `SET search_path`. Seguir el patrón establecido de las Edge Functions públicas pero con resolución de tenant.

## Tenant-Specific Edge Functions to Create

### 1. `inventory_management`
**Operations**: CRUD insumos, productos, recetas
```typescript
// Actions to implement
interface InventoryActions {
    list_insumos: { tenant_schema: string }
    create_insumo: { tenant_schema: string, data: InsumoData }
    update_insumo: { tenant_schema: string, insumo_id: number, data: Partial<InsumoData> }
    list_productos: { tenant_schema: string }
    create_producto: { tenant_schema: string, data: ProductoData }
    // ... más actions
}
```

### 2. `orders_management`  
**Operations**: Order lifecycle, mesa assignments  
```typescript
interface OrderActions {
    create_order: { tenant_schema: string, mesa_id: number }
    add_product_to_order: { tenant_schema: string, order_id: number, product_data: any }
    list_orders: { tenant_schema: string, status?: string }
    update_order_status: { tenant_schema: string, order_id: number, status: string }
}
```

### 3. `tables_management`
**Operations**: Mesa status, occupation tracking
```typescript  
interface TableActions {
    list_tables: { tenant_schema: string }
    create_table: { tenant_schema: string, data: TableData }
    update_table_status: { tenant_schema: string, table_id: number, occupied: boolean }
}
```

### 4. `reports_management`
**Operations**: Dashboard data, analytics
```typescript
interface ReportActions {
    daily_summary: { tenant_schema: string, date?: string }
    dashboard_data: { tenant_schema: string }
    inventory_report: { tenant_schema: string }
}
```

## RPC Functions to Create
Seguir patrón de las RPCs públicas pero con tenant scope:

```sql
-- Template pattern
CREATE OR REPLACE FUNCTION public.tenant_inventory_operations(
    tenant_schema TEXT,
    action TEXT,
    operation_data JSONB DEFAULT '{}'::JSONB
) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    result JSONB;
    schema_exists BOOLEAN;
BEGIN
    -- Validate tenant schema exists
    SELECT EXISTS (
        SELECT 1 FROM public.tenants 
        WHERE schema_name = tenant_schema 
        AND status = 'active'
    ) INTO schema_exists;
    
    IF NOT schema_exists THEN
        RETURN jsonb_build_object('success', false, 'error', 'tenant_not_found');
    END IF;

    -- Set search path for tenant operations
    EXECUTE format('SET LOCAL search_path = %I, public', tenant_schema);
    
    -- Execute action-specific logic
    CASE action
        WHEN 'list_insumos' THEN
            SELECT jsonb_agg(to_jsonb(i)) INTO result FROM insumos i;
        WHEN 'create_insumo' THEN
            -- Implementation for create
        WHEN 'list_productos' THEN  
            SELECT jsonb_agg(to_jsonb(p)) INTO result FROM productos p;
        -- ... más actions
    END CASE;
    
    RETURN jsonb_build_object('success', true, 'data', COALESCE(result, '[]'::jsonb));
EXCEPTION
    WHEN OTHERS THEN
        RETURN jsonb_build_object('success', false, 'error', SQLERRM);
END;
$$;
```

## Implementation Strategy
### Phase 1: RPCs (1 semana)
1. Create `tenant_inventory_operations()` RPC
2. Create `tenant_orders_operations()` RPC  
3. Create `tenant_tables_operations()` RPC
4. Create `tenant_reports_operations()` RPC
5. Validate with direct SQL calls

### Phase 2: Edge Functions (1 semana)  
1. Create Edge Function files following existing pattern
2. Implement tenant resolution logic
3. Call appropriate RPCs with `tenant_schema`
4. Deploy and test locally

### Phase 3: Integration (1 semana)
1. Update FastAPI routers to use new Edge Functions
2. Migrate protected/ endpoints 
3. Integration tests
4. Performance validation

## Tenant Resolution Pattern
```typescript
// In each tenant-specific Edge Function
async function resolveTenantSchema(req: Request): Promise<string | null> {
    // 1. Try JWT claims (tenant_id)
    // 2. Try X-Tenant-ID header  
    // 3. Try tenant_users mapping via auth.users.id
    // 4. Validate against public.tenants
}

export default async function handler(req: Request) {
    const tenantSchema = await resolveTenantSchema(req);
    if (!tenantSchema) {
        return errorResponse('tenant_not_found', 'Cannot resolve tenant', 400);
    }
    
    const { action, ...actionData } = await req.json();
    
    const result = await supabase.rpc('tenant_inventory_operations', {
        tenant_schema: tenantSchema,
        action: action,
        operation_data: actionData || {}
    });
    
    return successResponse(result.data);
}
```

## Files to Create
### Migraciones SQL  
- `add_tenant_inventory_rpcs.sql`
- `add_tenant_orders_rpcs.sql`
- `add_tenant_tables_rpcs.sql` 
- `add_tenant_reports_rpcs.sql`

### Edge Functions
- `supabase/functions/inventory_management/index.ts`
- `supabase/functions/orders_management/index.ts`
- `supabase/functions/tables_management/index.ts`
- `supabase/functions/reports_management/index.ts`

### Shared Utilities
- Update `supabase/functions/_shared/tenant-resolver.ts`  
- Update `supabase/functions/_shared/types.ts`

## Dependencies
- Based on: Existing 5 Edge Functions success pattern
- Uses: `apply_tenant_template()` for tenant schema structure
- Enables: PBI-004 (FastAPI router migration to these functions)

## Definition of Done
- [ ] 4 new Edge Functions deployed locally and working
- [ ] 4 new RPCs handle all tenant-specific operations
- [ ] Tenant resolution works across all functions
- [ ] Bruno API collections extended for tenant operations  
- [ ] Performance: tenant operations <500ms response time
- [ ] Ready for FastAPI integration (PBI-004)

## Priority: Medium
## Effort: 8 story points  
## Assignee: Backend Team