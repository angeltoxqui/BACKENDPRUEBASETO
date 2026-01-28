


SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;


COMMENT ON SCHEMA "public" IS 'standard public schema';



CREATE EXTENSION IF NOT EXISTS "hypopg" WITH SCHEMA "extensions";






CREATE EXTENSION IF NOT EXISTS "index_advisor" WITH SCHEMA "extensions";






CREATE EXTENSION IF NOT EXISTS "pg_graphql" WITH SCHEMA "graphql";






CREATE EXTENSION IF NOT EXISTS "pg_stat_statements" WITH SCHEMA "extensions";






CREATE EXTENSION IF NOT EXISTS "pgcrypto" WITH SCHEMA "extensions";






CREATE EXTENSION IF NOT EXISTS "supabase_vault" WITH SCHEMA "vault";






CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA "extensions";






CREATE OR REPLACE FUNCTION "public"."add_superadmin_by_email"("p_email" "text") RETURNS "uuid"
    LANGUAGE "plpgsql" SECURITY DEFINER
    SET "search_path" TO 'public'
    AS $$
declare
  v_user_id uuid;
begin
  select id into v_user_id from auth.users where email = p_email limit 1;
  if v_user_id is null then
    raise exception 'No existe auth.users con email %', p_email;
  end if;

  insert into public.superadmins (user_id, email, is_active)
  values (v_user_id, p_email, true)
  on conflict (user_id) do update set is_active = true, email = excluded.email;

  return v_user_id;
end;
$$;


ALTER FUNCTION "public"."add_superadmin_by_email"("p_email" "text") OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."create_store_tenant"("p_tenant_id" bigint, "p_store_name" "text", "p_plan" "text", "p_owner_user_id" "uuid", "p_admin_name" "text" DEFAULT NULL::"text", "p_actor_user_id" "uuid" DEFAULT NULL::"uuid") RETURNS "text"
    LANGUAGE "plpgsql" SECURITY DEFINER
    SET "search_path" TO 'public'
    AS $_$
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
$_$;


ALTER FUNCTION "public"."create_store_tenant"("p_tenant_id" bigint, "p_store_name" "text", "p_plan" "text", "p_owner_user_id" "uuid", "p_admin_name" "text", "p_actor_user_id" "uuid") OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."is_owner_of_tenant"("p_tenant_id" bigint) RETURNS boolean
    LANGUAGE "sql" SECURITY DEFINER
    SET "search_path" TO 'public', 'auth'
    AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.tenant_users tu
    WHERE tu.tenant_id = p_tenant_id
      AND tu.user_id = auth.uid()
      AND tu.role = 'owner'
  );
$$;


ALTER FUNCTION "public"."is_owner_of_tenant"("p_tenant_id" bigint) OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."is_superadmin"() RETURNS boolean
    LANGUAGE "sql" SECURITY DEFINER
    SET "search_path" TO 'public', 'auth'
    AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.superadmins sa
    WHERE sa.user_id = auth.uid()
      AND sa.is_active = true
  );
$$;


ALTER FUNCTION "public"."is_superadmin"() OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."provision_tenant"("p_tenant_id" bigint, "p_name" "text", "p_owner_user_id" "uuid" DEFAULT NULL::"uuid", "p_created_by" "uuid" DEFAULT NULL::"uuid") RETURNS "text"
    LANGUAGE "plpgsql" SECURITY DEFINER
    SET "search_path" TO 'public'
    AS $_$
declare
  v_schema text;
  v_schema_suffix text;
begin
  if p_tenant_id is null or p_tenant_id < 1 then
    raise exception 'tenant_id inválido (debe ser >= 1)';
  end if;

  v_schema_suffix := lpad(p_tenant_id::text, 6, '0');
  v_schema := 'tenant_' || v_schema_suffix;

  insert into public.tenants (tenant_id, name, owner_user_id, status, created_by, updated_by)
  values (p_tenant_id, p_name, p_owner_user_id, 'pending', p_created_by, p_created_by)
  on conflict (tenant_id) do update
    set name = excluded.name,
        owner_user_id = excluded.owner_user_id,
        updated_at = now(),
        updated_by = excluded.updated_by;

  execute format('create schema if not exists %I', v_schema);

  execute format($sql$
    create table if not exists %I.products (
      id bigserial primary key,
      sku text null,
      name text not null,
      description text null,
      price numeric(12,2) not null default 0,
      stock int not null default 0,
      created_at timestamptz not null default now(),
      updated_at timestamptz not null default now()
    )
  $sql$, v_schema);

  execute format($sql$
    create table if not exists %I.tables (
      id bigserial primary key,
      number int not null,
      seats int not null default 4,
      status text not null default 'free',
      note text null,
      created_at timestamptz not null default now(),
      constraint uq_tables_number unique (number),
      constraint chk_tables_status check (status in ('free','busy','reserved','inactive'))
    )
  $sql$, v_schema);

  execute format($sql$
    create table if not exists %I.orders (
      id bigserial primary key,
      external_id text null,
      status text not null default 'open',
      total numeric(12,2) not null default 0,
      table_id bigint null,
      created_at timestamptz not null default now(),
      updated_at timestamptz not null default now(),
      constraint chk_orders_status check (status in ('open','in_progress','ready','delivered','paid','cancelled'))
    )
  $sql$, v_schema);

  execute format($sql$
    create table if not exists %I.order_items (
      id bigserial primary key,
      order_id bigint not null,
      product_id bigint not null,
      qty int not null,
      price numeric(12,2) not null,
      created_at timestamptz not null default now()
    )
  $sql$, v_schema);

  execute format($sql$
    create table if not exists %I.inventory (
      id bigserial primary key,
      product_id bigint not null,
      qty int not null default 0,
      last_updated timestamptz not null default now(),
      constraint uq_inventory_product unique (product_id)
    )
  $sql$, v_schema);

  execute format($sql$
    create table if not exists %I.billing (
      id bigserial primary key,
      order_id bigint not null,
      amount numeric(12,2) not null default 0,
      method text not null default 'cash',
      paid_at timestamptz null,
      created_at timestamptz not null default now(),
      constraint chk_billing_method check (method in ('cash','card','transfer','other'))
    )
  $sql$, v_schema);

  -- FKs (con nombres únicos)
  begin
    execute format('alter table %I.orders add constraint %I foreign key (table_id) references %I.tables(id) on delete set null',
      v_schema, 'fk_orders_table_' || v_schema_suffix, v_schema);
  exception when duplicate_object then null; end;

  begin
    execute format('alter table %I.order_items add constraint %I foreign key (order_id) references %I.orders(id) on delete cascade',
      v_schema, 'fk_order_items_order_' || v_schema_suffix, v_schema);
  exception when duplicate_object then null; end;

  begin
    execute format('alter table %I.order_items add constraint %I foreign key (product_id) references %I.products(id) on delete restrict',
      v_schema, 'fk_order_items_product_' || v_schema_suffix, v_schema);
  exception when duplicate_object then null; end;

  begin
    execute format('alter table %I.inventory add constraint %I foreign key (product_id) references %I.products(id) on delete cascade',
      v_schema, 'fk_inventory_product_' || v_schema_suffix, v_schema);
  exception when duplicate_object then null; end;

  begin
    execute format('alter table %I.billing add constraint %I foreign key (order_id) references %I.orders(id) on delete cascade',
      v_schema, 'fk_billing_order_' || v_schema_suffix, v_schema);
  exception when duplicate_object then null; end;

  insert into public.schema_migration_history (schema_name, migration_name, checksum, applied_by)
  values (v_schema, 'base_v1', null, p_created_by)
  on conflict (schema_name, migration_name) do nothing;

  update public.tenants
    set status = 'active',
        updated_at = now(),
        updated_by = p_created_by
  where tenant_id = p_tenant_id;

  return v_schema;
end;
$_$;


ALTER FUNCTION "public"."provision_tenant"("p_tenant_id" bigint, "p_name" "text", "p_owner_user_id" "uuid", "p_created_by" "uuid") OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."set_updated_at"() RETURNS "trigger"
    LANGUAGE "plpgsql"
    AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;


ALTER FUNCTION "public"."set_updated_at"() OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."tenant_insumo_after_insert_expense"() RETURNS "trigger"
    LANGUAGE "plpgsql" SECURITY DEFINER
    SET "search_path" TO 'public'
    AS $$
BEGIN
  INSERT INTO public.tenant_insumo_usage (
    tenant_id,
    insumo_id,
    expense_id,
    quantity
  )
  VALUES (
    NEW.tenant_id,
    NEW.insumo_id,
    NEW.id,
    NEW.quantity
  );

  RETURN NEW;
END;
$$;


ALTER FUNCTION "public"."tenant_insumo_after_insert_expense"() OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."tenant_insumo_after_update_expense"() RETURNS "trigger"
    LANGUAGE "plpgsql" SECURITY DEFINER
    SET "search_path" TO 'public'
    AS $$
BEGIN
  UPDATE public.tenant_insumo_usage
  SET quantity = NEW.quantity
  WHERE expense_id = NEW.id;

  RETURN NEW;
END;
$$;


ALTER FUNCTION "public"."tenant_insumo_after_update_expense"() OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."tenant_insumo_before_delete_block_if_used"() RETURNS "trigger"
    LANGUAGE "plpgsql" SECURITY DEFINER
    SET "search_path" TO 'public'
    AS $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM public.tenant_insumo_usage tiu
    WHERE tiu.insumo_id = OLD.id
  ) THEN
    RAISE EXCEPTION
      'No se puede eliminar el insumo %, está siendo usado',
      OLD.id
      USING ERRCODE = '23503';
  END IF;

  RETURN OLD;
END;
$$;


ALTER FUNCTION "public"."tenant_insumo_before_delete_block_if_used"() OWNER TO "postgres";


CREATE OR REPLACE FUNCTION "public"."tenants_block_schema_mutation"() RETURNS "trigger"
    LANGUAGE "plpgsql"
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


ALTER FUNCTION "public"."tenants_block_schema_mutation"() OWNER TO "postgres";




ALTER PUBLICATION "supabase_realtime" OWNER TO "postgres";


GRANT USAGE ON SCHEMA "public" TO "postgres";
GRANT USAGE ON SCHEMA "public" TO "anon";
GRANT USAGE ON SCHEMA "public" TO "authenticated";
GRANT USAGE ON SCHEMA "public" TO "service_role";
GRANT USAGE ON SCHEMA "public" TO "app_backend";
GRANT USAGE ON SCHEMA "public" TO "service_rol";





























































































































































































GRANT ALL ON FUNCTION "public"."add_superadmin_by_email"("p_email" "text") TO "anon";
GRANT ALL ON FUNCTION "public"."add_superadmin_by_email"("p_email" "text") TO "authenticated";
GRANT ALL ON FUNCTION "public"."add_superadmin_by_email"("p_email" "text") TO "service_role";



REVOKE ALL ON FUNCTION "public"."create_store_tenant"("p_tenant_id" bigint, "p_store_name" "text", "p_plan" "text", "p_owner_user_id" "uuid", "p_admin_name" "text", "p_actor_user_id" "uuid") FROM PUBLIC;
GRANT ALL ON FUNCTION "public"."create_store_tenant"("p_tenant_id" bigint, "p_store_name" "text", "p_plan" "text", "p_owner_user_id" "uuid", "p_admin_name" "text", "p_actor_user_id" "uuid") TO "service_role";
GRANT ALL ON FUNCTION "public"."create_store_tenant"("p_tenant_id" bigint, "p_store_name" "text", "p_plan" "text", "p_owner_user_id" "uuid", "p_admin_name" "text", "p_actor_user_id" "uuid") TO "app_backend";



REVOKE ALL ON FUNCTION "public"."is_owner_of_tenant"("p_tenant_id" bigint) FROM PUBLIC;
GRANT ALL ON FUNCTION "public"."is_owner_of_tenant"("p_tenant_id" bigint) TO "service_role";



REVOKE ALL ON FUNCTION "public"."is_superadmin"() FROM PUBLIC;
GRANT ALL ON FUNCTION "public"."is_superadmin"() TO "service_role";



GRANT ALL ON FUNCTION "public"."provision_tenant"("p_tenant_id" bigint, "p_name" "text", "p_owner_user_id" "uuid", "p_created_by" "uuid") TO "anon";
GRANT ALL ON FUNCTION "public"."provision_tenant"("p_tenant_id" bigint, "p_name" "text", "p_owner_user_id" "uuid", "p_created_by" "uuid") TO "authenticated";
GRANT ALL ON FUNCTION "public"."provision_tenant"("p_tenant_id" bigint, "p_name" "text", "p_owner_user_id" "uuid", "p_created_by" "uuid") TO "service_role";



GRANT ALL ON FUNCTION "public"."set_updated_at"() TO "anon";
GRANT ALL ON FUNCTION "public"."set_updated_at"() TO "authenticated";
GRANT ALL ON FUNCTION "public"."set_updated_at"() TO "service_role";



REVOKE ALL ON FUNCTION "public"."tenant_insumo_after_insert_expense"() FROM PUBLIC;
GRANT ALL ON FUNCTION "public"."tenant_insumo_after_insert_expense"() TO "anon";
GRANT ALL ON FUNCTION "public"."tenant_insumo_after_insert_expense"() TO "authenticated";
GRANT ALL ON FUNCTION "public"."tenant_insumo_after_insert_expense"() TO "service_role";



REVOKE ALL ON FUNCTION "public"."tenant_insumo_after_update_expense"() FROM PUBLIC;
GRANT ALL ON FUNCTION "public"."tenant_insumo_after_update_expense"() TO "anon";
GRANT ALL ON FUNCTION "public"."tenant_insumo_after_update_expense"() TO "authenticated";
GRANT ALL ON FUNCTION "public"."tenant_insumo_after_update_expense"() TO "service_role";



REVOKE ALL ON FUNCTION "public"."tenant_insumo_before_delete_block_if_used"() FROM PUBLIC;
GRANT ALL ON FUNCTION "public"."tenant_insumo_before_delete_block_if_used"() TO "anon";
GRANT ALL ON FUNCTION "public"."tenant_insumo_before_delete_block_if_used"() TO "authenticated";
GRANT ALL ON FUNCTION "public"."tenant_insumo_before_delete_block_if_used"() TO "service_role";



GRANT ALL ON FUNCTION "public"."tenants_block_schema_mutation"() TO "anon";
GRANT ALL ON FUNCTION "public"."tenants_block_schema_mutation"() TO "authenticated";
GRANT ALL ON FUNCTION "public"."tenants_block_schema_mutation"() TO "service_role";






























ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON SEQUENCES TO "postgres";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON SEQUENCES TO "anon";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON SEQUENCES TO "authenticated";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON SEQUENCES TO "service_role";






ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON FUNCTIONS TO "postgres";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON FUNCTIONS TO "anon";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON FUNCTIONS TO "authenticated";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON FUNCTIONS TO "service_role";






ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON TABLES TO "postgres";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON TABLES TO "anon";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON TABLES TO "authenticated";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON TABLES TO "service_role";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT SELECT ON TABLES TO "service_rol";































