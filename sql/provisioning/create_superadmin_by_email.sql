-- Añade un superadmin buscando el usuario en auth.users por email.
-- Recomendación: crear primero el usuario con Admin API (service_role) y luego ejecutar esta función.
-- Ejemplo Admin API (server): supabase.auth.admin.createUser({ email, password, email_confirm: true })

create or replace function public.add_superadmin_by_email(p_email text)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  v_user_id uuid;
begin
  -- Buscar en auth.users (tabla administrada por Supabase Auth)
  select id into v_user_id from auth.users where email = p_email limit 1;

  if v_user_id is null then
    -- Si no existe, lanzar excepción con instrucción clara (no crear usuarios desde SQL)
    raise exception 'No existe auth.users con email %. Crea el usuario con Admin API y vuelve a ejecutar esta función.', p_email;
  end if;

  insert into public.superadmins (user_id, email, is_active)
  values (v_user_id, p_email, true)
  on conflict (user_id) do update set is_active = true, email = excluded.email;

  return v_user_id;
end;
$$;

-- Uso:
-- 1) Crear user via Admin API (server-side)
-- 2) Ejecutar: select public.add_superadmin_by_email('admin@example.com');
