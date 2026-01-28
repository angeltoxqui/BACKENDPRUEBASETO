-- 1) Deny-all to anonymous/authenticated by default
DROP POLICY IF EXISTS insumos_deny_all ON insumos;
CREATE POLICY insumos_deny_all ON insumos
  FOR ALL TO anon, authenticated
  USING (false) WITH CHECK (false);

-- 2) Allow backend/service_role (safe for service-role invocations)
-- NOTE: 'service_role' is a logical name used in templates; ensure your service connections actually use a role that bypasses RLS.
CREATE POLICY insumos_backend_access ON insumos
  FOR ALL TO service_role
  USING (true) WITH CHECK (true);

-- 3) (Optional) Allow owners/creators via auth.uid() if you store owner UUIDs:
-- CREATE POLICY insumos_owner ON insumos
--   FOR SELECT, UPDATE, DELETE TO authenticated
--   USING ((select auth.uid()) = created_by::text);

-- 4) Enable RLS after validating the policies:
ALTER TABLE insumos ENABLE ROW LEVEL SECURITY;