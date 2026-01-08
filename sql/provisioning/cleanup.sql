-- Limpieza / rollback (ejecutar con cuidado). Hacer backup antes.
begin;

-- Drop provisioning + helpers
drop function if exists public.create_store_tenant(bigint, text, text, uuid, text, uuid) cascade;
drop function if exists public.tenant_insumo_after_insert_expense() cascade;
drop function if exists public.tenant_insumo_after_update_expense() cascade;
drop function if exists public.tenant_insumo_before_delete_block_if_used() cascade;
drop function if exists public.set_updated_at() cascade;

-- Drop public tables (si realmente deseas eliminar metadata)
drop table if exists public.schema_migration_history cascade;
drop table if exists public.tenant_users cascade;
drop table if exists public.superadmins cascade;
drop table if exists public.tenants cascade;

commit;
