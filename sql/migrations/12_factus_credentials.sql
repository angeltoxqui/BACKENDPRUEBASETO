-- ============================================================================
-- Migration 12: Factus Credentials on public.tenants
-- Purpose: Add Factus (DIAN electronic invoicing) credential columns to tenants
-- Depends on: 01_remote_schema.sql (tenants table must exist)
-- Idempotent: IF NOT EXISTS on all columns
-- ============================================================================

ALTER TABLE public.tenants
  ADD COLUMN IF NOT EXISTS factus_client_id text,
  ADD COLUMN IF NOT EXISTS factus_password text,
  ADD COLUMN IF NOT EXISTS factus_secret text,
  ADD COLUMN IF NOT EXISTS factus_email text;

COMMENT ON COLUMN public.tenants.factus_client_id IS 'Factus Client ID for electronic invoicing (DIAN)';
COMMENT ON COLUMN public.tenants.factus_password IS 'Factus Password for electronic invoicing';
COMMENT ON COLUMN public.tenants.factus_secret IS 'Factus Secret Key for electronic invoicing';
COMMENT ON COLUMN public.tenants.factus_email IS 'Email registered with Factus for DIAN compliance';
