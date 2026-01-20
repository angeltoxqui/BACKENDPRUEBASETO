---
ID: PBI-0017
Title: Hardening y actualización de seguridad para Supabase `public` schema
Status: Proposed
Priority: P0
Owner: TBD
Estimate: 0.5d
Created: 2026-01-19
Tags: supabase, db, public-schema, security, rls
---

## Contexto (scope)
- **Este PBI aplica únicamente a Supabase Postgres → schema `public`.**
- `public` se usa como metadata/ACL para el backend (p. ej. `public.superadmins`, `public.tenants`, `public.tenant_users`, `public.schema_migration_history`).
- No incluye ni asume nada de Railway ni de schemas tenant (datos operativos de tiendas).

## Problema
El archivo [sql/supabase/public.schema.sql](../../../sql/supabase/public.schema.sql) está deprecado como “source of truth” (export parcial “for context only”) y no incluye hardening de seguridad (RLS/policies) ni constraints esenciales.

## Objetivo
Actualizar y endurecer el schema `public` en Supabase para que:
- tenga integridad (constraints) y no genere duplicados/huérfanos,
- tenga reglas de seguridad explícitas (RLS/policies) adecuadas para un backend-only,
- sea compatible con el backend actual (que valida usuarios por JWT Supabase y consulta metadata/ACL en `public`).

## Acceptance Criteria
- [ ] El SQL se puede ejecutar en el **SQL Editor de Supabase** (sin herramientas externas).
- [ ] Constraints:
  - [ ] `public.schema_migration_history` tiene `UNIQUE(schema_name, migration_name)`.
  - [ ] `public.tenant_users` tiene `UNIQUE(tenant_id, user_id)`.
  - [ ] FK `public.tenant_users.tenant_id → public.tenants.tenant_id` tiene `ON DELETE CASCADE`.
- [ ] Auditing:
  - [ ] `public.tenants.updated_at` se actualiza automáticamente en `UPDATE`.
  - [ ] `public.tenants.tenant_id` y `public.tenants.schema_name` quedan efectivamente inmutables (bloqueo por trigger).
- [ ] Seguridad:
  - [ ] RLS queda habilitado en `public.tenants`, `public.superadmins`, `public.tenant_users`, `public.schema_migration_history`.
  - [ ] Policies explícitas “backend-only” para `anon`/`authenticated` (deny-all), dejando operaciones al backend vía `service_role`/SQL privilegiado.

## Tasks (prioritized)
1. Ejecutar el SQL propuesto (abajo) en un proyecto Supabase de staging.
2. Verificar con queries de verificación (abajo) que constraints, triggers, RLS y policies quedaron activos.
3. Documentar en el PR de despliegue cómo aplicar este cambio y el racional de seguridad (backend-only).
4. (Opcional) Crear una migración Supabase CLI equivalente para despliegue repetible.
5. Implementar cambios mínimos en el backend para compatibilidad con el `public` hardened (ver sección "Backend changes" abajo).
6. Investigar y corregir funciones con problemas de rol/search_path en `public` detectadas en ejecución de pruebas:
  - `public.tenants_block_schema_mutation` — role mutable search_path (revisar seguridad y comportamiento de trigger)
  - `public.set_updated_at` — role mutable search_path (revisar seguridad y comportamiento de trigger)
  Acción: asegurar que las funciones no cambien `search_path` de forma insegura, establecer `SECURITY DEFINER` y propietario controlado si corresponde, y añadir tests que verifiquen comportamiento bajo RLS.

## Backend changes (scope limitado)
- El backend debe adaptarse a la versión hardening de `public` sin cambiar la arquitectura multi‑tenant (los schemas tenant siguen residiendo en la DB operativa). Los cambios mínimos a implementar son:
  - `get_current_superadmin()` debe validar superadmins por `user_id` (UUID) usando el claim `sub` del JWT Supabase y `public.superadmins.user_id`.
  - El endpoint de provisioning (`POST /superadmin/stores` o `/api/super-admin/stores`) debe obtener o crear el `owner_user_id` (UUID) en Supabase Auth antes de invocar la RPC `public.create_store_tenant(...)` y llamar a la función usando la firma esperada (owner_user_id UUID en lugar de owner_email). Si no es posible crear owner en Auth, documentar el flujo manual.
  - Registrar migraciones en `public.schema_migration_history` debe seguir la constraint `UNIQUE(schema_name, migration_name)` (usar INSERT ... ON CONFLICT DO NOTHING cuando aplique).
  - Añadir tests unitarios/fixture para verificar que `get_current_superadmin()` rechaza si `public.superadmins.is_active = false`.

## Acceptance Criteria (backend)
- [ ] `get_current_superadmin()` usa `claims['sub']` para validar contra `public.superadmins.user_id`.
- [ ] Provisioning endpoint crea/invoca owner en Supabase Auth o documenta el paso manual, y llama la RPC con `owner_user_id` (UUID).
- [ ] Scripts/runners que insertan en `public.schema_migration_history` usan `ON CONFLICT DO NOTHING` o equivalente para evitar duplicados.
- [ ] Tests agregados/verificados: superadmin auth, provisioning RPC flow (mocked), migraciones idempotentes.

## Rollout notes
- Ejecutar primero en staging y verificar `pg_policies`, triggers y constraints antes de aplicar en producción.
- Mantener archivo SQL en PR como referencia y copiarlo al editor SQL de Supabase para ejecución manual supervisada (o convertirlo a migración CLI tras validación).

## SQL (Supabase SQL Editor)

> Nota: **destructivo**. Este script elimina y recrea el schema `public` relevante para hardening. Úsalo solo en staging cuando se requiera reset total. Incluye ajustes para RLS/policies y una pequeña rutina para marcar RPCs `SECURITY DEFINER` si existen.

<!-- IMPORTANT: The SQL below currently contains the legacy implementations of several helper functions (notably
`public.set_updated_at()` and `public.tenants_block_schema_mutation()`). These functions are flagged in the
Tasks section above as requiring search_path/role hardening. The script that follows is intentionally included as a
"before" snapshot for review. The hardened implementations (applied as part of this PBI) MUST:

- explicitly set a safe search_path at the start of the function body (for example: `PERFORM set_config('search_path', 'pg_catalog,public', true);`),
- be created/altered with `SECURITY DEFINER`, and
- have an explicit controlled owner (for example `postgres` or a dedicated migrations role) set via `ALTER FUNCTION ... OWNER TO <role>`.

Below we provide an example hardened implementation and test guidance. Do NOT run the example blindly in production;
use it as the canonical pattern when applying the hardening changes in staging and CI.
-->

-- Example: hardened `set_updated_at` function (pattern)
-- Note: this is illustrative; adapt language/owner/privileges to your environment.
-- CREATE OR REPLACE FUNCTION public.set_updated_at()
-- RETURNS TRIGGER
-- LANGUAGE plpgsql
-- SECURITY DEFINER
-- AS $$
-- BEGIN
--   -- ensure a minimal, safe search_path for any objects referenced inside the function
--   PERFORM set_config('search_path', 'pg_catalog,public', true);
--   NEW.updated_at = now();
--   RETURN NEW;
-- END;
-- $$;
--
-- After creating the function, set a controlled owner (example):
-- ALTER FUNCTION public.set_updated_at() OWNER TO postgres;

-- Example: hardened `tenants_block_schema_mutation` function (pattern)
-- CREATE OR REPLACE FUNCTION public.tenants_block_schema_mutation()
-- RETURNS TRIGGER
-- LANGUAGE plpgsql
-- SECURITY DEFINER
-- AS $$
-- BEGIN
--   PERFORM set_config('search_path', 'pg_catalog,public', true);
--   IF NEW.tenant_id IS DISTINCT FROM OLD.tenant_id THEN
--     RAISE EXCEPTION 'tenant_id is immutable';
--   END IF;
--   IF NEW.schema_name IS DISTINCT FROM OLD.schema_name THEN
--     RAISE EXCEPTION 'schema_name is immutable';
--   END IF;
--   RETURN NEW;
-- END;
-- $$;
-- ALTER FUNCTION public.tenants_block_schema_mutation() OWNER TO postgres;

-- Test guidance: add integration tests that exercise behavior under RLS, for example:
-- - `backend/tests/integration/test_public_rls.py`: verify that anon/authenticated roles are denied access and that
--   privileged RPCs succeed under `service_role`/SECURITY DEFINER functions. Include tests that call the trigger
--   paths and assert `updated_at` changes and immutability protections trigger expected errors.

-- If instead you prefer this file to remain a pure historical snapshot, add a short header explicitly marking it as
-- a "before" snapshot and reference the hardened SQL file or migration that will be applied in the PBI changes.

```sql
BEGIN;

-- 0) RESET total (destructivo)
DROP TABLE IF EXISTS public.schema_migration_history CASCADE;
DROP TABLE IF EXISTS public.tenant_users CASCADE;
DROP TABLE IF EXISTS public.superadmins CASCADE;
DROP TABLE IF EXISTS public.tenants CASCADE;

DROP FUNCTION IF EXISTS public.set_updated_at();
DROP FUNCTION IF EXISTS public.tenants_block_schema_mutation();

-- 1) Tablas (recreate)
CREATE TABLE public.tenants (
  id bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  tenant_id bigint NOT NULL UNIQUE CHECK (tenant_id >= 1),
  schema_name text GENERATED ALWAYS AS (
    'tenant_'::text || lpad((tenant_id)::text, 6, '0'::text)
  ) STORED,
  name text NOT NULL,
  status text NOT NULL DEFAULT 'active'::text CHECK (status = ANY (ARRAY['active'::text, 'suspended'::text])),
  plan text NOT NULL DEFAULT 'basic'::text CHECK (plan = ANY (ARRAY['basic'::text, 'pro'::text, 'enterprise'::text])),
  revenue numeric NOT NULL DEFAULT 0,
  next_payment timestamp with time zone,
  db_url text,
  meta jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamp with time zone NOT NULL DEFAULT now(),
  updated_at timestamp with time zone NOT NULL DEFAULT now(),
  created_by uuid,
  updated_by uuid
);

CREATE TABLE public.superadmins (
  id bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  user_id uuid NOT NULL UNIQUE,
  email text,
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamp with time zone NOT NULL DEFAULT now()
);

CREATE TABLE public.tenant_users (
  id bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  tenant_id bigint NOT NULL,
  user_id uuid NOT NULL,
  role text NOT NULL CHECK (role = ANY (ARRAY['owner'::text, 'admin'::text])),
  created_at timestamp with time zone NOT NULL DEFAULT now(),
  CONSTRAINT tenant_users_unique UNIQUE (tenant_id, user_id),
  CONSTRAINT tenant_users_tenant_id_fkey
    FOREIGN KEY (tenant_id) REFERENCES public.tenants(tenant_id) ON DELETE CASCADE
);

CREATE TABLE public.schema_migration_history (
  id bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  schema_name text NOT NULL,
  migration_name text NOT NULL,
  checksum text,
  applied_at timestamp with time zone NOT NULL DEFAULT now(),
  applied_by uuid,
  CONSTRAINT schema_migration_unique UNIQUE (schema_name, migration_name)
);

-- 2) Functions + triggers
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION public.tenants_block_schema_mutation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
  IF NEW.tenant_id IS DISTINCT FROM OLD.tenant_id THEN
    RAISE EXCEPTION 'tenant_id is immutable';
  END IF;
  IF NEW.schema_name IS DISTINCT FROM OLD.schema_name THEN
    RAISE EXCEPTION 'schema_name is immutable';
  END IF;
  RETURN NEW;
END;
$$;

CREATE TRIGGER trg_tenants_updated_at
BEFORE UPDATE ON public.tenants
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_tenants_block_schema_mutation
BEFORE UPDATE ON public.tenants
FOR EACH ROW EXECUTE FUNCTION public.tenants_block_schema_mutation();

-- 3) RLS + policies: deny anon/authenticated by default (backend-only)
ALTER TABLE public.tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.superadmins ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tenant_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.schema_migration_history ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenants_deny_all ON public.tenants
  FOR ALL TO anon, authenticated
  USING (false) WITH CHECK (false);

CREATE POLICY superadmins_deny_all ON public.superadmins
  FOR ALL TO anon, authenticated
  USING (false) WITH CHECK (false);

CREATE POLICY tenant_users_deny_all ON public.tenant_users
  FOR ALL TO anon, authenticated
  USING (false) WITH CHECK (false);

CREATE POLICY schema_migration_deny_all ON public.schema_migration_history
  FOR ALL TO anon, authenticated
  USING (false) WITH CHECK (false);

-- Optional: revoke default privileges for anon/authenticated to be explicit (defense in depth)
-- Note: Supabase en general protege mediante policies; este REVOKE es complementario.
REVOKE ALL ON TABLE public.tenants FROM anon, authenticated;
REVOKE ALL ON TABLE public.superadmins FROM anon, authenticated;
REVOKE ALL ON TABLE public.tenant_users FROM anon, authenticated;
REVOKE ALL ON TABLE public.schema_migration_history FROM anon, authenticated;

-- 5) Make any existing provisioning RPCs SECURITY DEFINER (safe, idempotent)
-- We do not assume a single signature for create_store_tenant; iterate over pg_proc entries.
DO $$
DECLARE
  r RECORD;
BEGIN
  FOR r IN
    SELECT p.oid::regprocedure::text AS sig
    FROM pg_proc p
    JOIN pg_namespace n ON p.pronamespace = n.oid
    WHERE p.proname = 'create_store_tenant' AND n.nspname = 'public'
  LOOP
    EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER', r.sig);
    -- Optionally ensure owner is postgres (or a controlled admin role)
    -- EXECUTE format('ALTER FUNCTION %s OWNER TO postgres', r.sig);
  END LOOP;
END $$;

COMMIT;

-- Usage note: when your backend inserts into public.schema_migration_history use
-- INSERT ... ON CONFLICT DO NOTHING to respect the UNIQUE constraint added above.

-- Example:
-- INSERT INTO public.schema_migration_history(schema_name, migration_name, checksum, applied_by)
-- VALUES ('tenant_000001','20260119_add_constraints','<sha256>', current_setting('request.jwt.claims')::json ->> 'sub')
-- ON CONFLICT (schema_name, migration_name) DO NOTHING;

-- End of script
```

## Queries de verificación (Supabase SQL Editor)

```sql
-- Constraints
select conname, conrelid::regclass as table_name
from pg_constraint
where conname in ('schema_migration_unique', 'tenant_users_unique', 'tenant_users_tenant_id_fkey')
order by conname;

-- Triggers
select tgname, tgrelid::regclass as table_name
from pg_trigger
where tgname in ('trg_tenants_updated_at', 'trg_tenants_block_schema_mutation')
order by tgname;

-- RLS
select n.nspname as schema, c.relname as table, c.relrowsecurity as rls_enabled
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public'
  and c.relname in ('tenants','superadmins','tenant_users','schema_migration_history')
order by c.relname;

-- Policies
select schemaname, tablename, policyname, roles, cmd
from pg_policies
where schemaname = 'public'
  and tablename in ('tenants','superadmins','tenant_users','schema_migration_history')
order by tablename, policyname;
```
