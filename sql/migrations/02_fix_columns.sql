-- ============================================================================
-- Migration 02: Add name/email columns for email-based user management
-- Purpose: Add columns to superadmins and tenant_users
-- Source: supabase/migrations/20260201023424_fix_columns.sql
-- Depends on: 01_remote_schema.sql (tables must exist from supabase baseline)
-- ============================================================================

-- 1. ALTER TABLE: public.superadmins
ALTER TABLE public.superadmins 
ADD COLUMN IF NOT EXISTS name text;

COMMENT ON COLUMN public.superadmins.name IS 'Display name of the superadmin';
COMMENT ON COLUMN public.superadmins.email IS 'Email address of the superadmin';

-- 2. ALTER TABLE: public.tenant_users
ALTER TABLE public.tenant_users 
ADD COLUMN IF NOT EXISTS name text;

ALTER TABLE public.tenant_users 
ADD COLUMN IF NOT EXISTS email text;

ALTER TABLE public.tenant_users 
ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'active' 
CHECK (status = ANY (ARRAY['active'::text, 'suspended'::text]));

COMMENT ON COLUMN public.tenant_users.name IS 'Display name of the tenant user';
COMMENT ON COLUMN public.tenant_users.email IS 'Email address (cached from auth.users)';
COMMENT ON COLUMN public.tenant_users.status IS 'Status within tenant (active|suspended)';

-- 3. Indexes for email lookups
CREATE INDEX IF NOT EXISTS idx_tenant_users_email 
ON public.tenant_users(email) 
WHERE email IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_tenant_users_tenant_email 
ON public.tenant_users(tenant_id, email) 
WHERE email IS NOT NULL;
