-- Seed de datos mock para tenant_000001
-- Requisitos:
-- - Ya existe el schema tenant_000001 (creado por public.create_store_tenant)
-- - Ya existen las tablas dentro del schema (employees, insumos, productos, recetas, receta_insumo, mesas, ordenes, orden_items, cashier_sessions, payments, expenses)
-- - Extensión pgcrypto habilitada (para gen_random_uuid si la usas; aquí usamos UUIDs fijos)
--
-- Cómo usar:
-- 1) Abrir Supabase -> SQL Editor
-- 2) Pegar y ejecutar
--
-- Nota: es mayormente “re-runnable”. Mesas/Insumos/Employees usan upsert.

begin;

set local search_path = tenant_000001, public;

-- =========================
-- Employees
-- =========================
insert into employees (auth_user_id, full_name, role, permissions, in_shift, is_active)
values
  ('00000000-0000-0000-0000-000000000001', 'Owner Demo', 'admin', '[]'::jsonb, false, true),
  ('00000000-0000-0000-0000-000000000002', 'Mesero 1', 'mesero', '[]'::jsonb, true, true),
  ('00000000-0000-0000-0000-000000000003', 'Cocinero 1', 'cocinero', '[]'::jsonb, false, true),
  ('00000000-0000-0000-0000-000000000004', 'Cajero 1', 'cajero', '[]'::jsonb, true, true)
on conflict (auth_user_id) do update
set
  full_name = excluded.full_name,
  role = excluded.role,
  permissions = excluded.permissions,
  in_shift = excluded.in_shift,
  is_active = excluded.is_active,
  updated_at = now();

-- =========================
-- Mesas
-- =========================
insert into mesas (number, status, updated_at)
values
  (1, 'libre', now()),
  (2, 'libre', now()),
  (3, 'libre', now()),
  (4, 'libre', now()),
  (5, 'libre', now())
on conflict (number) do update
set status = excluded.status,
    updated_at = now();

-- =========================
-- Insumos (inventario)
-- Nota: por triggers, insertar con stock > 0 crea gastos automáticos en expenses
-- =========================
insert into insumos (name, unit, cost, current_stock, max_stock, is_active, created_at, updated_at)
values
  ('Harina', 'kg', 2.500, 25.000, 50.000, true, now(), now()),
  ('Queso Mozzarella', 'kg', 8.900, 12.000, 25.000, true, now(), now()),
  ('Tomate', 'kg', 3.200, 10.000, 20.000, true, now(), now()),
  ('Carne molida', 'kg', 9.500, 8.000, 15.000, true, now(), now()),
  ('Pan hamburguesa', 'pz', 0.450, 60.000, 120.000, true, now(), now()),
  ('Lechuga', 'kg', 2.100, 5.000, 10.000, true, now(), now()),
  ('Aceite', 'lt', 4.700, 6.000, 12.000, true, now(), now())
on conflict (name) do update
set
  unit = excluded.unit,
  cost = excluded.cost,
  current_stock = excluded.current_stock,
  max_stock = excluded.max_stock,
  is_active = excluded.is_active,
  updated_at = now();

-- =========================
-- Productos + Recetas
-- =========================
with p as (
  insert into productos (name, price, category, is_active, created_at, updated_at)
  values
    ('Pizza Margarita', 120.00, 'Pizzas', true, now(), now()),
    ('Hamburguesa Clásica', 95.00, 'Hamburguesas', true, now(), now())
  returning id, name
), r as (
  insert into recetas (product_id, note)
  select p.id, 'Receta base' from p
  on conflict (product_id) do update set note = excluded.note
  returning id, product_id
), map as (
  -- Mapeo receta -> insumo -> cantidad
  select
    r.id as receta_id,
    i.id as ingredient_id,
    x.quantity,
    x.note
  from r
  join productos pr on pr.id = r.product_id
  join lateral (
    values
      -- Pizza Margarita
      ('Pizza Margarita', 'Harina', 0.300::numeric(12,3), 'Masa'),
      ('Pizza Margarita', 'Queso Mozzarella', 0.200::numeric(12,3), 'Topping'),
      ('Pizza Margarita', 'Tomate', 0.150::numeric(12,3), 'Salsa'),
      ('Pizza Margarita', 'Aceite', 0.010::numeric(12,3), 'Salsa'),

      -- Hamburguesa Clásica
      ('Hamburguesa Clásica', 'Pan hamburguesa', 1.000::numeric(12,3), 'Pan'),
      ('Hamburguesa Clásica', 'Carne molida', 0.180::numeric(12,3), 'Carne'),
      ('Hamburguesa Clásica', 'Lechuga', 0.030::numeric(12,3), 'Ensalada')
  ) as x(product_name, ingredient_name, quantity, note)
    on x.product_name = pr.name
  join insumos i
    on i.name = x.ingredient_name
)
insert into receta_insumo (receta_id, ingredient_id, quantity, note)
select receta_id, ingredient_id, quantity, note
from map;

-- =========================
-- Sesión de caja + Orden demo + Pago demo
-- =========================
with sess as (
  insert into cashier_sessions (is_open, base, opened_at, opened_by)
  values (true, 100.00, now(), '00000000-0000-0000-0000-000000000004')
  returning id
), mesa as (
  select id from mesas where number = 1 limit 1
), p_pizza as (
  select id, price from productos where name = 'Pizza Margarita' order by id desc limit 1
), p_burger as (
  select id, price from productos where name = 'Hamburguesa Clásica' order by id desc limit 1
), ord as (
  insert into ordenes (table_id, status, created_at, total, tip, payment_method)
  select
    mesa.id,
    'pagado',
    now(),
    (p_pizza.price * 1) + (p_burger.price * 2),
    10.00,
    'tarjeta'
  from mesa, p_pizza, p_burger
  returning id
), items as (
  insert into orden_items (order_id, product_id, qty, unit_price, note)
  select ord.id, p_pizza.id, 1, p_pizza.price, 'Sin aceitunas' from ord, p_pizza
  union all
  select ord.id, p_burger.id, 2, p_burger.price, 'Término medio' from ord, p_burger
  returning id
)
insert into payments (order_id, cashier_session_id, method, amount, paid_at)
select ord.id, sess.id, 'tarjeta', (select total from ordenes where id = ord.id), now()
from ord, sess;

-- (Opcional) marcar mesa como libre de nuevo
update mesas
set status = 'libre', updated_at = now()
where number = 1;

commit;
