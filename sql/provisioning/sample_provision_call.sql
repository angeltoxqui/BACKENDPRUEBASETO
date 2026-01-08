-- Llamada de ejemplo a la función provisioning
-- Reemplaza OWNER_AUTH_USER_UUID y ACTOR_USER_UUID por UUIDs reales de auth.users.

select public.create_store_tenant(
  1,                       -- tenant_id
  'Demo Store',            -- store name
  'basic',                 -- plan
  'OWNER_AUTH_USER_UUID',  -- owner_user_id (auth.users.id)
  'Owner Name',            -- admin name (opcional)
  'ACTOR_USER_UUID'        -- actor_user_id (opcional)
);
