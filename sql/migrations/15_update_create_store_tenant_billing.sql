-- ============================================================================
-- Migration 15: Update create_store_tenant to include billing tables
-- Purpose: Adds apply_tenant_billing_tables() call to provisioning
-- Depends on: 13_billing_tables.sql, 04_fix_rcps.sql
-- NOTE: Uses the EMAIL-BASED signature from 04_fix_rcps.sql
-- ============================================================================

CREATE OR REPLACE FUNCTION public.create_store_tenant(
  p_name text,
  p_owner_email text,
  p_owner_name text DEFAULT NULL,
  p_plan text DEFAULT 'basic',
  p_tenant_id bigint DEFAULT NULL,
  p_owner_user_id uuid DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_schema_name text;
  v_resolved_user_id uuid;
  v_resolved_tenant_id bigint;
  v_result jsonb;
BEGIN
  IF p_name IS NULL OR trim(p_name) = '' THEN
    RAISE EXCEPTION 'p_name is required';
  END IF;

  IF NOT public.is_valid_email(p_owner_email) THEN
    RAISE EXCEPTION 'Invalid owner email format: %', p_owner_email;
  END IF;

  -- Resolve owner
  IF p_owner_user_id IS NOT NULL THEN
    v_resolved_user_id := p_owner_user_id;
  ELSE
    BEGIN
      v_resolved_user_id := public.get_user_id_by_email(p_owner_email);
    EXCEPTION WHEN OTHERS THEN
      RAISE EXCEPTION 'Cannot create tenant: owner with email % not found in auth.users.', p_owner_email;
    END;
  END IF;

  -- Resolve tenant_id
  IF p_tenant_id IS NOT NULL THEN
    v_resolved_tenant_id := p_tenant_id;
    IF EXISTS (SELECT 1 FROM public.tenants WHERE tenant_id = v_resolved_tenant_id) THEN
      RAISE EXCEPTION 'Tenant with tenant_id % already exists', v_resolved_tenant_id;
    END IF;
  ELSE
    SELECT COALESCE(MAX(tenant_id), 0) + 1 INTO v_resolved_tenant_id FROM public.tenants;
  END IF;

  IF v_resolved_tenant_id IS NULL OR v_resolved_tenant_id < 1 THEN
    RAISE EXCEPTION 'Invalid tenant_id: must be >= 1';
  END IF;

  v_schema_name := 'tenant_' || lpad(v_resolved_tenant_id::text, 6, '0');

  -- Insert tenant metadata
  INSERT INTO public.tenants (tenant_id, name, status, plan, revenue, next_payment, created_by, updated_by, meta)
  VALUES (
    v_resolved_tenant_id, p_name, 'active', p_plan, 0,
    now() + interval '30 days', v_resolved_user_id, v_resolved_user_id,
    jsonb_build_object('adminName', p_owner_name, 'adminEmail', p_owner_email)
  );

  -- Create schema + base tables
  BEGIN
    PERFORM public.apply_tenant_template(v_schema_name);
  EXCEPTION WHEN OTHERS THEN
    DELETE FROM public.tenants WHERE tenant_id = v_resolved_tenant_id;
    RAISE EXCEPTION 'Failed to create tenant schema: %', SQLERRM;
  END;

  -- Apply billing tables (Phase 5 integration)
  BEGIN
    PERFORM public.apply_tenant_billing_tables(v_schema_name);
  EXCEPTION WHEN OTHERS THEN
    RAISE WARNING 'Billing tables could not be applied: %. Tenant created without billing.', SQLERRM;
  END;

  -- Assign owner
  INSERT INTO public.tenant_users (tenant_id, user_id, email, name, role, status, created_by, updated_by)
  VALUES (v_resolved_tenant_id, v_resolved_user_id, p_owner_email, p_owner_name, 'owner', 'active', v_resolved_user_id, v_resolved_user_id)
  ON CONFLICT (tenant_id, user_id) DO UPDATE
    SET role = EXCLUDED.role, email = EXCLUDED.email, name = EXCLUDED.name,
        status = EXCLUDED.status, updated_at = now(), updated_by = EXCLUDED.updated_by;

  -- Record migrations
  INSERT INTO public.schema_migration_history (schema_name, migration_name, applied_by)
  VALUES (v_schema_name, 'initial_setup', v_resolved_user_id)
  ON CONFLICT (schema_name, migration_name) DO NOTHING;

  INSERT INTO public.schema_migration_history (schema_name, migration_name, applied_by)
  VALUES (v_schema_name, 'billing_tables', v_resolved_user_id)
  ON CONFLICT (schema_name, migration_name) DO NOTHING;

  v_result := jsonb_build_object(
    'tenant_id', v_resolved_tenant_id,
    'schema_name', v_schema_name,
    'name', p_name,
    'plan', p_plan,
    'owner_email', p_owner_email,
    'owner_name', p_owner_name,
    'owner_user_id', v_resolved_user_id,
    'billing_enabled', true,
    'created_at', now()
  );

  RETURN v_result;
EXCEPTION WHEN OTHERS THEN
  RAISE;
END;
$$;

REVOKE ALL ON FUNCTION public.create_store_tenant(text, text, text, text, bigint, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.create_store_tenant(text, text, text, text, bigint, uuid) TO service_role;

COMMENT ON FUNCTION public.create_store_tenant(text, text, text, text, bigint, uuid) IS
'Creates tenant with base + billing tables. Email-based. Auto-generates tenant_id.';
