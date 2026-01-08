-- GastroPOS Pro / Rootventory — Setup DB (Supabase Postgres)
-- Multi-tenant schema-per-tenant + Supabase Auth + provisioning function
-- tenant_id numérico, schema tenant_000001 (6 dígitos)

begin;

-- Extensiones útiles
create extension if not exists pgcrypto;

-- =========================
-- Helpers generales
-- =========================
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- =========================
-- Trigger funciones GENÉRICAS (NO van dentro de create_store_tenant)
-- Usan TG_TABLE_SCHEMA para operar en el schema tenant correcto
-- =========================

-- Crea gasto automático al crear insumo con stock inicial > 0
create or replace function public.tenant_insumo_after_insert_expense()
returns trigger
language plpgsql
as $$
declare
  v_schema text := tg_table_schema;
begin
  if new.current_stock is not null and new.current_stock > 0 then
    execute format(
      'insert into %I.expenses(type, amount, note, ingredient_id, stock_delta, created_at)
       values ($1, $2, $3, $4, $5, now())',
      v_schema
    )
    using
      'inventory_init',
      round((new.current_stock * new.cost)::numeric, 2),
      'Stock inicial',
      new.id,
      new.current_stock;
  end if;

  return new;
end;
$$;

-- Crea gasto automático si aumenta el stock (restock)
create or replace function public.tenant_insumo_after_update_expense()
returns trigger
language plpgsql
as $$
declare
  v_schema text := tg_table_schema;
  v_delta numeric(12,3);
begin
  v_delta := new.current_stock - old.current_stock;

  if v_delta > 0 then
    execute format(
      'insert into %I.expenses(type, amount, note, ingredient_id, stock_delta, created_at)
       values ($1, $2, $3, $4, $5, now())',
      v_schema
    )
    using
      'inventory_restock',
      round((v_delta * new.cost)::numeric, 2),
      'Ajuste/compra de stock',
      new.id,
      v_delta;
  end if;

  return new;
end;
$$;

-- Bloquear delete de insumo si está usado en receta de producto activo
create or replace function public.tenant_insumo_before_delete_block_if_used()
returns trigger
language plpgsql
as $$
declare
  v_schema text := tg_table_schema;
  v_dummy int;
begin
  execute format(
    'select 1
       from %I.receta_insumo ri
       join %I.recetas r on r.id = ri.receta_id
       join %I.productos p on p.id = r.product_id
      where ri.ingredient_id = $1
        and p.is_active = true
      limit 1',
    v_schema, v_schema, v_schema
  )
  into v_dummy
  using old.id;

  if v_dummy is not null then
    raise exception 'No se puede borrar: insumo usado en receta de producto activo';
  end if;

  return old;
end;
$$;

-- =========================
-- PUBLIC (global / multi-tenant metadata)
-- =========================

create table if not exists public.tenants (
  id            bigserial primary key,
  tenant_id     bigint not null unique,
  schema_name   text generated always as ('tenant_' || lpad(tenant_id::text, 6, '0')) stored,

  name          text not null,
  status        text not null default 'active', -- active | suspended
  plan          text not null default 'basic',  -- basic | pro | enterprise

  revenue       numeric(14,2) not null default 0,
  next_payment  timestamptz null,

  db_url        text null, -- futuro: DB-per-tenant
  meta          jsonb not null default '{}'::jsonb,

  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),
  created_by    uuid null, -- auth.users.id
  updated_by    uuid null, -- auth.users.id

  constraint tenants_tenant_id_chk check (tenant_id >= 1),
  constraint tenants_status_chk check (status in ('active','suspended')),
  constraint tenants_plan_chk check (plan in ('basic','pro','enterprise'))
);

drop trigger if exists trg_tenants_updated_at on public.tenants;
create trigger trg_tenants_updated_at
before update on public.tenants
for each row execute function public.set_updated_at();

create index if not exists idx_tenants_schema on public.tenants(schema_name);
create index if not exists idx_tenants_status on public.tenants(status);

create table if not exists public.superadmins (
  id         bigserial primary key,
  user_id    uuid not null unique, -- auth.users.id
  email      text null,
  is_active  boolean not null default true,
  created_at timestamptz not null default now()
);

create table if not exists public.tenant_users (
  id         bigserial primary key,
  tenant_id  bigint not null references public.tenants(tenant_id) on delete cascade,
  user_id    uuid not null, -- auth.users.id
  role       text not null, -- owner | admin
  created_at timestamptz not null default now(),
  constraint tenant_users_unique unique (tenant_id, user_id),
  constraint tenant_users_role_chk check (role in ('owner','admin'))
);

create index if not exists idx_tenant_users_tenant on public.tenant_users(tenant_id);
create index if not exists idx_tenant_users_user on public.tenant_users(user_id);

create table if not exists public.schema_migration_history (
  id             bigserial primary key,
  schema_name    text not null,
  migration_name text not null,
  checksum       text null,
  applied_at     timestamptz not null default now(),
  applied_by     uuid null,
  constraint schema_migration_unique unique (schema_name, migration_name)
);

create index if not exists idx_schema_migration_schema on public.schema_migration_history(schema_name);

-- =========================
-- RLS básico en public
-- =========================
create or replace function public.is_superadmin()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists(
    select 1 from public.superadmins sa
    where sa.is_active = true
      and sa.user_id = (select auth.uid())
  );
$$;

create or replace function public.is_owner_of_tenant(p_tenant_id bigint)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists(
    select 1 from public.tenant_users tu
    where tu.tenant_id = p_tenant_id
      and tu.role = 'owner'
      and tu.user_id = (select auth.uid())
  );
$$;

alter table public.tenants enable row level security;
alter table public.superadmins enable row level security;
alter table public.tenant_users enable row level security;
alter table public.schema_migration_history enable row level security;

drop policy if exists tenants_select on public.tenants;
create policy tenants_select
on public.tenants
for select
to authenticated
using (
  (select public.is_superadmin())
  or (select public.is_owner_of_tenant(tenant_id))
);

drop policy if exists tenants_write on public.tenants;
create policy tenants_write
on public.tenants
for all
to authenticated
using ((select public.is_superadmin()))
with check ((select public.is_superadmin()));

drop policy if exists superadmins_all on public.superadmins;
create policy superadmins_all
on public.superadmins
for all
to authenticated
using ((select public.is_superadmin()))
with check ((select public.is_superadmin()));

drop policy if exists tenant_users_select on public.tenant_users;
create policy tenant_users_select
on public.tenant_users
for select
to authenticated
using (
  (select public.is_superadmin())
  or (select public.is_owner_of_tenant(tenant_id))
);

drop policy if exists tenant_users_write on public.tenant_users;
create policy tenant_users_write
on public.tenant_users
for all
to authenticated
using ((select public.is_superadmin()))
with check ((select public.is_superadmin()));

drop policy if exists schema_migration_all on public.schema_migration_history;
create policy schema_migration_all
on public.schema_migration_history
for all
to authenticated
using ((select public.is_superadmin()))
with check ((select public.is_superadmin()));

-- =========================
-- FUNCIÓN provisioning: crea schema + tablas internas (tenant)
-- =========================
create or replace function public.create_store_tenant(
  p_tenant_id bigint,
  p_store_name text,
  p_plan text,
  p_owner_user_id uuid,
  p_admin_name text default null,
  p_actor_user_id uuid default null
)
returns text
language plpgsql
security definer
set search_path = public
as $$
declare
  v_schema text;
  v_suffix text;
begin
  if p_tenant_id is null or p_tenant_id < 1 then
    raise exception 'tenant_id inválido (>= 1)';
  end if;

  if p_store_name is null or length(trim(p_store_name)) < 2 then
    raise exception 'store_name inválido';
  end if;

  if p_plan is null or p_plan not in ('basic','pro','enterprise') then
    raise exception 'plan inválido (basic|pro|enterprise)';
  end if;

  if p_owner_user_id is null then
    raise exception 'owner_user_id requerido (UUID de Supabase Auth)';
  end if;

  v_suffix := lpad(p_tenant_id::text, 6, '0');
  v_schema := 'tenant_' || v_suffix;

  -- Crear/actualizar tenant global
  insert into public.tenants (tenant_id, name, status, plan, revenue, next_payment, created_by, updated_by, meta)
  values (
    p_tenant_id,
    p_store_name,
    'active',
    p_plan,
    0,
    now() + interval '30 days',
    p_actor_user_id,
    p_actor_user_id,
    jsonb_build_object('adminName', p_admin_name)
  )
  on conflict (tenant_id) do update
    set name = excluded.name,
        status = excluded.status,
        plan = excluded.plan,
        updated_at = now(),
        updated_by = excluded.updated_by,
        meta = public.tenants.meta || excluded.meta;

  -- Asignar owner global
  insert into public.tenant_users (tenant_id, user_id, role)
  values (p_tenant_id, p_owner_user_id, 'owner')
  on conflict (tenant_id, user_id) do update set role = excluded.role;

  -- Crear schema tenant
  execute format('create schema if not exists %I', v_schema);

  -- employees
  execute format($sql$
    create table if not exists %I.employees (
      id bigserial primary key,
      auth_user_id uuid not null unique,
      full_name text not null default '',
      role text not null,
      permissions jsonb not null default '[]'::jsonb,
      in_shift boolean not null default false,
      is_active boolean not null default true,
      created_at timestamptz not null default now(),
      updated_at timestamptz not null default now(),
      constraint employees_role_chk check (role in ('admin','mesero','cocinero','cajero'))
    )
  $sql$, v_schema);

  execute format($sql$
    drop trigger if exists trg_employees_updated_at on %I.employees;
    create trigger trg_employees_updated_at
    before update on %I.employees
    for each row execute function public.set_updated_at();
  $sql$, v_schema, v_schema);

  -- Owner como admin interno
  execute format(
    'insert into %I.employees (auth_user_id, full_name, role, permissions, in_shift, is_active)
     values (%L, coalesce(%L, ''''), %L, ''[]''::jsonb, false, true)
     on conflict (auth_user_id) do update set role = excluded.role, is_active = true',
    v_schema,
    p_owner_user_id::text,
    p_admin_name,
    'admin'
  );

  -- insumos
  execute format($sql$
    create table if not exists %I.insumos (
      id bigserial primary key,
      name text not null unique,
      unit text not null,
      cost numeric(12,3) not null default 0,
      current_stock numeric(12,3) not null default 0,
      max_stock numeric(12,3) null,
      is_active boolean not null default true,
      created_at timestamptz not null default now(),
      updated_at timestamptz not null default now()
    )
  $sql$, v_schema);

  execute format($sql$
    drop trigger if exists trg_insumos_updated_at on %I.insumos;
    create trigger trg_insumos_updated_at
    before update on %I.insumos
    for each row execute function public.set_updated_at();
  $sql$, v_schema, v_schema);

  -- expenses
  execute format($sql$
    create table if not exists %I.expenses (
      id bigserial primary key,
      type text not null,
      amount numeric(14,2) not null,
      note text null,
      ingredient_id bigint null references %I.insumos(id) on delete set null,
      stock_delta numeric(12,3) null,
      created_at timestamptz not null default now(),
      created_by uuid null,
      constraint expenses_type_chk check (type in ('inventory_init','inventory_restock','operational'))
    )
  $sql$, v_schema, v_schema);

  -- triggers de gastos automáticos
  execute format($sql$
    drop trigger if exists trg_insumo_expense_insert on %I.insumos;
    create trigger trg_insumo_expense_insert
    after insert on %I.insumos
    for each row execute function public.tenant_insumo_after_insert_expense();
  $sql$, v_schema, v_schema);

  execute format($sql$
    drop trigger if exists trg_insumo_expense_update on %I.insumos;
    create trigger trg_insumo_expense_update
    after update of current_stock on %I.insumos
    for each row execute function public.tenant_insumo_after_update_expense();
  $sql$, v_schema, v_schema);

  -- productos
  execute format($sql$
    create table if not exists %I.productos (
      id bigserial primary key,
      name text not null,
      price numeric(14,2) not null default 0,
      category text null,
      is_active boolean not null default true,
      created_at timestamptz not null default now(),
      updated_at timestamptz not null default now()
    )
  $sql$, v_schema);

  execute format($sql$
    drop trigger if exists trg_productos_updated_at on %I.productos;
    create trigger trg_productos_updated_at
    before update on %I.productos
    for each row execute function public.set_updated_at();
  $sql$, v_schema, v_schema);

  -- recetas (1 producto -> 1 receta)
  execute format($sql$
    create table if not exists %I.recetas (
      id bigserial primary key,
      product_id bigint not null unique references %I.productos(id) on delete cascade,
      note text null
    )
  $sql$, v_schema, v_schema);

  execute format($sql$
    create table if not exists %I.receta_insumo (
      id bigserial primary key,
      receta_id bigint not null references %I.recetas(id) on delete cascade,
      ingredient_id bigint not null references %I.insumos(id) on delete restrict,
      quantity numeric(12,3) not null,
      note text null
    )
  $sql$, v_schema, v_schema, v_schema);

  -- bloquear delete de insumo si está en receta de producto activo
  execute format($sql$
    drop trigger if exists trg_block_delete_insumo on %I.insumos;
    create trigger trg_block_delete_insumo
    before delete on %I.insumos
    for each row execute function public.tenant_insumo_before_delete_block_if_used();
  $sql$, v_schema, v_schema);

  -- mesas
  execute format($sql$
    create table if not exists %I.mesas (
      id bigserial primary key,
      number int not null unique,
      status text not null default 'libre',
      updated_at timestamptz not null default now(),
      constraint mesas_status_chk check (status in ('libre','cocinando','servir','comiendo','pagando'))
    )
  $sql$, v_schema);

  -- ordenes
  execute format($sql$
    create table if not exists %I.ordenes (
      id bigserial primary key,
      table_id bigint not null references %I.mesas(id) on delete restrict,
      status text not null default 'pendiente',
      created_at timestamptz not null default now(),
      total numeric(14,2) not null default 0,
      tip numeric(14,2) not null default 0,
      payment_method text null,
      constraint ordenes_status_chk check (status in ('pendiente','listo','entregado','pagado','cancelado')),
      constraint ordenes_payment_method_chk check (payment_method is null or payment_method in ('efectivo','tarjeta','transferencia'))
    )
  $sql$, v_schema, v_schema);

  execute format($sql$
    create table if not exists %I.orden_items (
      id bigserial primary key,
      order_id bigint not null references %I.ordenes(id) on delete cascade,
      product_id bigint not null references %I.productos(id) on delete restrict,
      qty int not null default 1,
      unit_price numeric(14,2) not null default 0,
      note text null
    )
  $sql$, v_schema, v_schema, v_schema);

  -- caja
  execute format($sql$
    create table if not exists %I.cashier_sessions (
      id bigserial primary key,
      is_open boolean not null default true,
      base numeric(14,2) not null default 0,
      opened_at timestamptz not null default now(),
      closed_at timestamptz null,
      opened_by uuid null,
      closed_by uuid null
    )
  $sql$, v_schema);

  -- pagos
  execute format($sql$
    create table if not exists %I.payments (
      id bigserial primary key,
      order_id bigint not null unique references %I.ordenes(id) on delete cascade,
      cashier_session_id bigint null references %I.cashier_sessions(id) on delete set null,
      method text not null,
      amount numeric(14,2) not null,
      paid_at timestamptz not null default now(),
      constraint payments_method_chk check (method in ('efectivo','tarjeta','transferencia'))
    )
  $sql$, v_schema, v_schema, v_schema);

  -- tracking migración base
  insert into public.schema_migration_history(schema_name, migration_name, applied_by)
  values (v_schema, 'base_v1_rootventory', p_actor_user_id)
  on conflict (schema_name, migration_name) do nothing;

  return v_schema;
end;
$$;

commit;
