# PBI-003: Data Migration Strategy

**Epic**: Phase 1 - Database Unification  
**Priority**: High  
**Effort**: 1 día  
**Dependencies**: PBI-001, PBI-002  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Implementar strategy de migración para tenants existentes que usan templates anteriores al schema unificado. Crear scripts de backup, migración de datos, validación de integridad, y rollback procedures.

### **Migration Scenarios**
1. **Tenants with old apply_tenant_template()** - user_account → employees migration
2. **Tenants with test data** - UUID → BIGINT ID migration
3. **Empty tenants** - Direct application of unified template
4. **Data validation** - Integrity checks post-migration

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: Migration Scripts**
- [ ] Script para identificar tenants que requieren migración
- [ ] Backup automático antes de migración
- [ ] Data transformation scripts (user_account → employees, UUID → BIGINT)
- [ ] Validation scripts para integrity checks

### **AC-2: Rollback Capability**
- [ ] Rollback scripts for failed migrations
- [ ] Point-in-time restore capability
- [ ] Data consistency validation post-rollback

### **AC-3: Zero Data Loss**
- [ ] All existing data preserved in migration
- [ ] Business relationships maintained
- [ ] Audit trail preserved where possible

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: Migration Analysis (1 hour)**

```sql
-- File: sql/migrations/analyze_existing_tenants.sql
CREATE OR REPLACE FUNCTION analyze_tenant_schemas()
RETURNS jsonb AS $$
DECLARE
  v_tenant record;
  v_analysis jsonb := '[]'::jsonb;
  v_schema_info jsonb;
BEGIN
  FOR v_tenant IN 
    SELECT tenant_id, schema_name FROM public.tenants ORDER BY tenant_id
  LOOP
    -- Analyze each tenant schema structure
    v_schema_info := analyze_single_tenant_schema(v_tenant.schema_name);
    v_analysis := v_analysis || jsonb_build_object(
      'tenant_id', v_tenant.tenant_id,
      'schema_name', v_tenant.schema_name,
      'analysis', v_schema_info
    );
  END LOOP;
  
  RETURN jsonb_build_object(
    'total_tenants', jsonb_array_length(v_analysis),
    'tenants', v_analysis
  );
END;
$$;

CREATE OR REPLACE FUNCTION analyze_single_tenant_schema(p_schema_name text)
RETURNS jsonb AS $$
DECLARE
  v_tables text[];
  v_has_user_account boolean := false;
  v_has_employees boolean := false;
  v_id_type text;
  v_data_rows integer := 0;
BEGIN
  -- Check what tables exist
  SELECT array_agg(table_name) INTO v_tables
  FROM information_schema.tables 
  WHERE table_schema = p_schema_name;
  
  -- Check for auth table type
  v_has_user_account := 'user_account' = ANY(v_tables);
  v_has_employees := 'employees' = ANY(v_tables);
  
  -- Check ID type (UUID vs BIGINT)
  SELECT data_type INTO v_id_type
  FROM information_schema.columns 
  WHERE table_schema = p_schema_name 
  AND table_name = COALESCE(
    CASE WHEN v_has_employees THEN 'employees' ELSE 'user_account' END,
    'productos'  -- fallback
  )
  AND column_name = 'id'
  LIMIT 1;
  
  -- Count total data rows
  IF array_length(v_tables, 1) > 0 THEN
    EXECUTE format('SELECT (
      SELECT COALESCE(SUM((xpath(''//text()'', xml_count))[1]::text::int), 0)
      FROM (
        SELECT table_name, query_to_xml(format(''select count(*) from %I.%I'', %L, table_name), false, true, '''') AS xml_count
        FROM unnest(%L::text[]) AS table_name
      ) AS counts
    )', p_schema_name, p_schema_name, v_tables) INTO v_data_rows;
  END IF;
  
  RETURN jsonb_build_object(
    'tables', v_tables,
    'has_user_account', v_has_user_account,
    'has_employees', v_has_employees,
    'id_type', v_id_type,
    'data_rows', v_data_rows,
    'migration_needed', (v_has_user_account OR v_id_type = 'uuid' OR v_data_rows = 0)
  );
END;
$$;
```

### **Step 2: Backup Strategy (1 hour)**

```sql
-- File: sql/migrations/backup_tenant_schema.sql
CREATE OR REPLACE FUNCTION backup_tenant_schema(p_schema_name text)
RETURNS jsonb AS $$
DECLARE
  v_backup_schema text;
  v_tables text[];
  v_table_name text;
BEGIN
  v_backup_schema := p_schema_name || '_backup_' || to_char(now(), 'YYYYMMDDHH24MISS');
  
  -- Create backup schema
  EXECUTE format('CREATE SCHEMA %I', v_backup_schema);
  
  -- Get all tables to backup
  SELECT array_agg(table_name) INTO v_tables
  FROM information_schema.tables 
  WHERE table_schema = p_schema_name;
  
  -- Copy each table with data
  FOREACH v_table_name IN ARRAY v_tables
  LOOP
    EXECUTE format('CREATE TABLE %I.%I AS SELECT * FROM %I.%I', 
      v_backup_schema, v_table_name, p_schema_name, v_table_name);
  END LOOP;
  
  RETURN jsonb_build_object(
    'backup_schema', v_backup_schema,
    'original_schema', p_schema_name,
    'tables_backed_up', v_tables,
    'backup_timestamp', now()
  );
END;
$$;
```

### **Step 3: Migration Scripts (4 hours)**

```sql
-- File: sql/migrations/migrate_tenant_to_unified.sql
CREATE OR REPLACE FUNCTION migrate_tenant_to_unified(p_schema_name text)
RETURNS jsonb AS $$
DECLARE
  v_backup_result jsonb;
  v_analysis jsonb;
  v_migration_steps text[] := '{}';
BEGIN
  -- Step 1: Analyze current schema
  v_analysis := analyze_single_tenant_schema(p_schema_name);
  
  -- Step 2: Create backup
  v_backup_result := backup_tenant_schema(p_schema_name);
  
  -- Step 3: Migration based on analysis
  IF (v_analysis->>'migration_needed')::boolean THEN
    
    -- Handle user_account → employees migration
    IF (v_analysis->>'has_user_account')::boolean THEN
      PERFORM migrate_user_account_to_employees(p_schema_name);
      v_migration_steps := array_append(v_migration_steps, 'user_account_to_employees');
    END IF;
    
    -- Handle UUID → BIGINT migration
    IF v_analysis->>'id_type' = 'uuid' THEN
      PERFORM migrate_uuid_to_bigint_ids(p_schema_name);
      v_migration_steps := array_append(v_migration_steps, 'uuid_to_bigint_ids');
    END IF;
    
    -- Apply unified template to missing tables
    PERFORM add_missing_unified_tables(p_schema_name);
    v_migration_steps := array_append(v_migration_steps, 'add_missing_tables');
    
    -- Apply RLS policies
    PERFORM apply_rls_policies_to_schema(p_schema_name);
    v_migration_steps := array_append(v_migration_steps, 'apply_rls_policies');
    
  ELSE
    -- Schema is empty or already compatible
    PERFORM public.apply_unified_tenant_template(p_schema_name);
    v_migration_steps := array_append(v_migration_steps, 'apply_unified_template');
  END IF;
  
  -- Step 4: Validate migration
  PERFORM validate_migrated_schema(p_schema_name, v_backup_result->>'backup_schema');
  
  RETURN jsonb_build_object(
    'schema_name', p_schema_name,
    'migration_steps', v_migration_steps,
    'backup_info', v_backup_result,
    'analysis', v_analysis,
    'migrated_at', now()
  );
END;
$$;

-- Helper: Migrate user_account to employees
CREATE OR REPLACE FUNCTION migrate_user_account_to_employees(p_schema_name text)
RETURNS void AS $$
BEGIN
  -- Create employees table if not exists
  EXECUTE format('
    CREATE TABLE IF NOT EXISTS %I.employees (
      id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
      user_id UUID,
      username VARCHAR(50),
      email VARCHAR(100),
      role VARCHAR(30),
      in_shift BOOLEAN DEFAULT false,
      qr_token UUID,
      qr_expiry TIMESTAMPTZ,
      created_at TIMESTAMPTZ DEFAULT now(),
      updated_at TIMESTAMPTZ DEFAULT now(),
      created_by UUID,
      updated_by UUID
    )', p_schema_name);
  
  -- Migrate data from user_account if exists
  IF EXISTS (SELECT 1 FROM information_schema.tables 
             WHERE table_schema = p_schema_name AND table_name = 'user_account') THEN
    EXECUTE format('
      INSERT INTO %I.employees (username, role, created_at)
      SELECT username, rol, fecha_creacion FROM %I.user_account
    ', p_schema_name, p_schema_name);
    
    -- Drop old table after migration
    EXECUTE format('DROP TABLE %I.user_account', p_schema_name);
  END IF;
END;
$$;

-- Helper: Migrate UUID to BIGINT IDs (complex - would need careful FK handling)
CREATE OR REPLACE FUNCTION migrate_uuid_to_bigint_ids(p_schema_name text)
RETURNS void AS $$
BEGIN
  -- This would be a complex migration requiring:
  -- 1. Create new tables with BIGINT IDs
  -- 2. Migrate data with ID mapping
  -- 3. Update all foreign key references
  -- 4. Drop old tables
  -- For now, log that this needs manual intervention
  RAISE NOTICE 'UUID to BIGINT migration requires manual intervention for schema %', p_schema_name;
END;
$$;

-- Helper: Add missing tables from unified template
CREATE OR REPLACE FUNCTION add_missing_unified_tables(p_schema_name text)
RETURNS void AS $$
DECLARE
  v_required_tables text[] := ARRAY[
    'employees', 'clientes', 'insumos', 'productos', 'recetas', 
    'receta_insumo', 'mesas', 'ordenes', 'detalle_orden', 
    'cashier_sessions', 'payments', 'expenses'
  ];
  v_existing_tables text[];
  v_missing_tables text[];
  v_table_name text;
BEGIN
  -- Get existing tables
  SELECT array_agg(table_name) INTO v_existing_tables
  FROM information_schema.tables 
  WHERE table_schema = p_schema_name;
  
  -- Find missing tables
  SELECT array_agg(t) INTO v_missing_tables
  FROM unnest(v_required_tables) t
  WHERE NOT (t = ANY(COALESCE(v_existing_tables, '{}'::text[])));
  
  -- Create missing tables using template logic
  IF array_length(v_missing_tables, 1) > 0 THEN
    FOREACH v_table_name IN ARRAY v_missing_tables
    LOOP
      PERFORM create_unified_table(p_schema_name, v_table_name);
    END LOOP;
  END IF;
END;
$$;

-- Validation function
CREATE OR REPLACE FUNCTION validate_migrated_schema(p_schema_name text, p_backup_schema text)
RETURNS jsonb AS $$
DECLARE
  v_validation_results jsonb := '{}'::jsonb;
  v_table_validations jsonb := '[]'::jsonb;
  v_table_name text;
  v_original_count integer;
  v_migrated_count integer;
BEGIN
  -- Validate each table that existed in backup
  FOR v_table_name IN 
    SELECT table_name FROM information_schema.tables 
    WHERE table_schema = p_backup_schema
  LOOP
    -- Count rows in original
    EXECUTE format('SELECT COUNT(*) FROM %I.%I', p_backup_schema, v_table_name) 
    INTO v_original_count;
    
    -- Count rows in migrated (if table still exists)
    IF EXISTS (SELECT 1 FROM information_schema.tables 
               WHERE table_schema = p_schema_name AND table_name = v_table_name) THEN
      EXECUTE format('SELECT COUNT(*) FROM %I.%I', p_schema_name, v_table_name) 
      INTO v_migrated_count;
    ELSE
      -- Table might have been renamed (user_account → employees)
      v_migrated_count := 0;
    END IF;
    
    v_table_validations := v_table_validations || jsonb_build_object(
      'table_name', v_table_name,
      'original_count', v_original_count,
      'migrated_count', v_migrated_count,
      'data_preserved', (v_original_count = v_migrated_count)
    );
  END LOOP;
  
  RETURN jsonb_build_object(
    'schema_name', p_schema_name,
    'backup_schema', p_backup_schema,
    'table_validations', v_table_validations,
    'validation_timestamp', now()
  );
END;
$$;
```

### **Step 4: Rollback Scripts (2 hours)**

```sql
-- File: sql/migrations/rollback_tenant_migration.sql
CREATE OR REPLACE FUNCTION rollback_tenant_migration(
  p_schema_name text, 
  p_backup_schema text
)
RETURNS jsonb AS $$
DECLARE
  v_tables text[];
  v_table_name text;
BEGIN
  -- Verify backup schema exists
  IF NOT EXISTS (SELECT 1 FROM information_schema.schemata WHERE schema_name = p_backup_schema) THEN
    RAISE EXCEPTION 'Backup schema % does not exist', p_backup_schema;
  END IF;
  
  -- Drop current schema
  EXECUTE format('DROP SCHEMA IF EXISTS %I CASCADE', p_schema_name);
  
  -- Rename backup schema back to original
  EXECUTE format('ALTER SCHEMA %I RENAME TO %I', p_backup_schema, p_schema_name);
  
  RETURN jsonb_build_object(
    'schema_name', p_schema_name,
    'restored_from', p_backup_schema,
    'rollback_timestamp', now()
  );
END;
$$;
```

---

## 🧪 **TESTING REQUIREMENTS**

### **Migration Tests**
```python
# backend/tests/database/test_data_migration.py
class TestDataMigration:
    def test_migrate_user_account_to_employees(self):
        """Test user_account migration preserves data"""
        
    def test_empty_tenant_migration(self):
        """Test empty tenant gets unified template"""
        
    def test_migration_validation(self):
        """Test validation detects data loss"""
        
    def test_rollback_procedure(self):
        """Test rollback restores original state"""
```

---

## ✅ **DEFINITION OF DONE**

### **Implementation Complete**
- [ ] Migration analysis scripts working
- [ ] Backup procedures automated
- [ ] Data migration scripts functional
- [ ] Rollback procedures tested

### **Data Integrity**
- [ ] Zero data loss in migration testing
- [ ] All business relationships preserved
- [ ] Migration validation comprehensive

### **Production Ready**
- [ ] Migration tested on staging environment
- [ ] Rollback procedures validated
- [ ] Ready for Phase 2 (Auth Integration)

---

**Status**: Ready for Implementation  
**Risk**: High (Data migration)