-- Crea un tenant de ejemplo (public.tenants + schema tenant_XXXXXX) usando public.create_store_tenant(...)
-- Requisitos:
-- - El usuario owner debe existir en Supabase Auth (auth.users)
-- - public.create_store_tenant(...) ya debe existir (ver sql/provisioning/base_setup.sql)

-- Ajusta este email al owner que creaste en Supabase Auth:
--   Authentication -> Users -> (email)

do $$
declare
  v_owner_email text := 'owner@example.com';
  v_owner_user_id uuid;
  v_tenant_id bigint;
  v_schema text;
begin
  -- 1) Obtener owner desde Supabase Auth
  select id into v_owner_user_id
  from auth.users
  where email = v_owner_email
  limit 1;

  if v_owner_user_id is null then
    raise exception 'No existe auth.users con email %. Crea ese usuario en Supabase Auth primero.', v_owner_email;
  end if;

  -- 2) Elegir tenant_id incremental (1,2,3...)
  select coalesce(max(tenant_id), 0) + 1
    into v_tenant_id
  from public.tenants;

  -- 3) Provisioning: crea/actualiza public.tenants + crea schema tenant_XXXXXX + tablas tenant
  v_schema := public.create_store_tenant(
    v_tenant_id,
    'Demo Store',
    'basic',
    v_owner_user_id,
    'Owner Demo',
    v_owner_user_id
  );

  raise notice 'Tenant creado: tenant_id=% schema=% owner=%', v_tenant_id, v_schema, v_owner_user_id;
end $$;

-- Verificación rápida (ejecuta luego si quieres):
-- select tenant_id, schema_name, name, status, plan from public.tenants order by tenant_id desc limit 5;
-- select schema_name from information_schema.schemata where schema_name like 'tenant\_%' order by schema_name desc limit 5;
