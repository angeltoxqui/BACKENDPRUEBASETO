-- Inserción directa (usa el UUID obtenido desde Admin API)
-- Reemplaza <USER_UUID> por el id real

insert into public.superadmins (user_id, email, is_active)
values ('<USER_UUID>','admin@example.com', true)
on conflict (user_id) do update set is_active = true, email = excluded.email;
