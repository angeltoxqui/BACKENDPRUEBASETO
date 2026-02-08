-- ============================================================================
-- Migration 03: Email helper functions
-- Purpose: is_valid_email, get_user_id_by_email, get_tenant_user_by_email, sync triggers
-- Source: supabase/migrations/20260201023428_fix_helpers.sql
-- Depends on: 02_fix_columns.sql
-- ============================================================================

-- 1. EMAIL VALIDATION
CREATE OR REPLACE FUNCTION public.is_valid_email(p_email text)
RETURNS boolean
LANGUAGE plpgsql
IMMUTABLE
AS $$
BEGIN
  RETURN p_email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$';
END;
$$;

COMMENT ON FUNCTION public.is_valid_email(text) IS 'Validates email format (RFC 5322 simplified)';

-- 2. USER LOOKUP BY EMAIL
CREATE OR REPLACE FUNCTION public.get_user_id_by_email(p_email text)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, auth
AS $$
DECLARE
  v_user_id uuid;
BEGIN
  IF NOT public.is_valid_email(p_email) THEN
    RAISE EXCEPTION 'Invalid email format: %', p_email;
  END IF;

  SELECT id INTO v_user_id FROM auth.users WHERE email = p_email LIMIT 1;

  IF v_user_id IS NULL THEN
    RAISE EXCEPTION 'User with email % not found in auth.users', p_email;
  END IF;

  RETURN v_user_id;
END;
$$;

COMMENT ON FUNCTION public.get_user_id_by_email(text) IS 'Resolves auth.users.id from email';

-- 3. TENANT USER LOOKUP BY EMAIL
CREATE OR REPLACE FUNCTION public.get_tenant_user_by_email(
  p_tenant_id bigint,
  p_email text
)
RETURNS public.tenant_users
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_tenant_user public.tenant_users;
BEGIN
  IF NOT public.is_valid_email(p_email) THEN
    RAISE EXCEPTION 'Invalid email format: %', p_email;
  END IF;

  SELECT * INTO v_tenant_user
  FROM public.tenant_users
  WHERE tenant_id = p_tenant_id AND email = p_email
  LIMIT 1;

  IF v_tenant_user IS NULL THEN
    RAISE EXCEPTION 'Tenant user with email % not found in tenant %', p_email, p_tenant_id;
  END IF;

  RETURN v_tenant_user;
END;
$$;

COMMENT ON FUNCTION public.get_tenant_user_by_email(bigint, text) IS 'Finds tenant_users by email';

-- 4. SYNC EMAIL TRIGGER
CREATE OR REPLACE FUNCTION public.sync_email_from_auth()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, auth
AS $$
BEGIN
  IF NEW.email IS NULL AND NEW.user_id IS NOT NULL THEN
    SELECT email INTO NEW.email FROM auth.users WHERE id = NEW.user_id;
  END IF;
  RETURN NEW;
END;
$$;

COMMENT ON FUNCTION public.sync_email_from_auth() IS 'Auto-populate email from auth.users';

-- 5. TRIGGERS
DROP TRIGGER IF EXISTS tenant_users_sync_email ON public.tenant_users;
CREATE TRIGGER tenant_users_sync_email
  BEFORE INSERT OR UPDATE OF user_id ON public.tenant_users
  FOR EACH ROW EXECUTE FUNCTION public.sync_email_from_auth();

DROP TRIGGER IF EXISTS superadmins_sync_email ON public.superadmins;
CREATE TRIGGER superadmins_sync_email
  BEFORE INSERT OR UPDATE OF user_id ON public.superadmins
  FOR EACH ROW EXECUTE FUNCTION public.sync_email_from_auth();

-- 6. GRANTS
GRANT EXECUTE ON FUNCTION public.is_valid_email(text) TO service_role;
GRANT EXECUTE ON FUNCTION public.get_user_id_by_email(text) TO service_role;
GRANT EXECUTE ON FUNCTION public.get_tenant_user_by_email(bigint, text) TO service_role;
