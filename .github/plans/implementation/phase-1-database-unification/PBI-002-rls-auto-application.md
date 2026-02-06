# PBI-002: RLS Auto-Application

**Epic**: Phase 1 - Database Unification  
**Priority**: High  
**Effort**: 1 día  
**Dependencies**: PBI-001 (Schema Template Unification)  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Implementar aplicación automática de Row Level Security (RLS) policies durante el tenant provisioning. Modificar `apply_unified_tenant_template()` para crear automáticamente policies que garanticen aislamiento por tenant y auth context validation.

### **Current State**
- RLS templates existen en `sql/migrations/templates/tenant_rls/policy_template.sql`
- Policies NO se aplican automáticamente durante provisioning
- Aislamiento depende solo de schema separation

### **Target State**
- RLS policies aplicadas automáticamente en provisioning
- Tenant isolation enforced at database level
- Auth context validation automática
- Service role bypass para Edge Functions

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: RLS Auto-Application**
- [ ] `apply_unified_tenant_template()` aplica RLS policies automáticamente
- [ ] Todas las tablas tenant tienen RLS enabled
- [ ] Policies creadas para: deny-all default + service_role bypass + user access

### **AC-2: Policy Templates**
- [ ] Policy templates actualizados para schema unificado
- [ ] Policies basadas en `auth.uid()` y tenant membership validation
- [ ] Service role bypass para Edge Functions operations

### **AC-3: Validation & Testing**
- [ ] RLS enforcement validado con different user contexts
- [ ] Tenant isolation probado (user A no puede ver tenant B data)
- [ ] Service role access validado para business operations

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: Update RLS Templates (2 hours)**

```sql
-- File: sql/templates/unified_rls_policies_v2.sql
CREATE OR REPLACE FUNCTION apply_rls_policies_to_schema(p_schema_name text)
RETURNS jsonb AS $$
DECLARE
  v_policies_applied text[] := '{}';
  v_table_name text;
BEGIN
  -- Apply RLS to each table in unified template
  FOR v_table_name IN SELECT unnest(ARRAY[
    'employees', 'clientes', 'insumos', 'productos', 'recetas', 
    'receta_insumo', 'mesas', 'ordenes', 'detalle_orden', 
    'cashier_sessions', 'payments', 'expenses'
  ]) LOOP
    -- Enable RLS
    EXECUTE format('ALTER TABLE %I.%I ENABLE ROW LEVEL SECURITY', p_schema_name, v_table_name);
    
    -- Deny all by default
    EXECUTE format('CREATE POLICY %I_deny_all ON %I.%I FOR ALL TO anon, authenticated USING (false) WITH CHECK (false)', 
      v_table_name, p_schema_name, v_table_name);
    
    -- Service role bypass
    EXECUTE format('CREATE POLICY %I_service_role ON %I.%I FOR ALL TO service_role USING (true) WITH CHECK (true)', 
      v_table_name, p_schema_name, v_table_name);
    
    -- User access based on tenant membership
    EXECUTE format('CREATE POLICY %I_tenant_users ON %I.%I FOR ALL TO authenticated USING (%s) WITH CHECK (%s)', 
      v_table_name, p_schema_name, v_table_name,
      get_tenant_access_condition(p_schema_name),
      get_tenant_access_condition(p_schema_name));
    
    v_policies_applied := array_append(v_policies_applied, v_table_name);
  END LOOP;
  
  RETURN jsonb_build_object('policies_applied', v_policies_applied, 'schema', p_schema_name);
END;
$$;

-- Tenant access condition helper
CREATE OR REPLACE FUNCTION get_tenant_access_condition(p_schema_name text)
RETURNS text AS $$
BEGIN
  RETURN format('EXISTS (
    SELECT 1 FROM public.tenant_users tu 
    JOIN public.tenants t ON t.tenant_id = tu.tenant_id
    WHERE tu.user_id = auth.uid() 
    AND t.schema_name = %L
    AND tu.status = ''active''
  )', p_schema_name);
END;
$$;
```

### **Step 2: Integrate RLS with Template Function (2 hours)**

```sql
-- Update apply_unified_tenant_template() to include RLS
CREATE OR REPLACE FUNCTION public.apply_unified_tenant_template(p_schema_name text)
RETURNS jsonb AS $$
DECLARE
  v_result jsonb;
  v_rls_result jsonb;
BEGIN
  -- Create all tables (existing implementation)
  -- ... table creation logic ...
  
  -- Apply RLS policies
  v_rls_result := apply_rls_policies_to_schema(p_schema_name);
  
  -- Combine results
  v_result := jsonb_build_object(
    'schema_name', p_schema_name,
    'tables_created', v_tables_created,
    'indexes_created', v_indexes_created,
    'rls_policies', v_rls_result
  );
  
  RETURN v_result;
END;
$$;
```

### **Step 3: Testing & Validation (4 hours)**

```python
# backend/tests/database/test_rls_policies.py
class TestRLSPolicies:
    def test_rls_enabled_on_all_tables(self, db_session):
        """Verify RLS is enabled on all tenant tables"""
        
    def test_tenant_isolation(self, db_session):
        """Test user cannot access other tenant data"""
        
    def test_service_role_bypass(self, db_session):
        """Test service role can access all data"""
        
    def test_authenticated_user_access(self, db_session):
        """Test authenticated user can access own tenant data"""

# Integration test for RLS with auth
class TestRLSWithAuth:
    def test_jwt_claims_tenant_access(self):
        """Test RLS works with real JWT claims"""
```

---

## 🧪 **TESTING REQUIREMENTS**

### **Unit Tests**
- RLS policy creation functions
- Tenant access condition validation  
- Policy template generation

### **Integration Tests**
- RLS enforcement with different user contexts
- Cross-tenant access prevention
- Service role operations functionality

### **Security Tests**  
- Attempt unauthorized cross-tenant access
- Verify policy bypass prevention
- Auth context validation

---

## ✅ **DEFINITION OF DONE**

### **Implementation Complete**
- [ ] RLS policies applied automatically in tenant provisioning
- [ ] All unified template tables have RLS enabled
- [ ] Policy templates updated for new schema
- [ ] Integration with `apply_unified_tenant_template()` working

### **Testing Complete**
- [ ] Unit tests for RLS functions pass
- [ ] Integration tests for tenant isolation pass  
- [ ] Security tests for unauthorized access prevention pass
- [ ] Performance impact of RLS measured and acceptable

### **Documentation Complete**
- [ ] RLS policy documentation updated
- [ ] Security model documented
- [ ] Troubleshooting guide for RLS issues

### **Review Complete**
- [ ] Security review of policy logic
- [ ] Performance review of RLS impact
- [ ] Ready for PBI-003 (Data Migration)

---

**Status**: Ready for Implementation  
**Risk**: Medium (Security-critical)