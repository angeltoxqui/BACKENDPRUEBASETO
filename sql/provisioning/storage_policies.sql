-- Políticas recomendadas para bucket tenant-qrs (QRs de empleados).
-- Asume que en storage.objects hay una columna 'owner_id' con el id/uuid del owner como texto.
-- Usa auth.uid() (devuelve uuid) para comparar identidad del usuario autenticado.

-- Nota: crea el bucket desde UI o con la API; aquí definimos policies en SQL.

-- Asegurar que el esquema storage tiene RLS habilitado (supabase lo gestiona normalmente)
-- Policy: solo el owner (auth.uid()) puede seleccionar sus archivos en 'tenant-qrs'
drop policy if exists "Tenant QR: owner select" on storage.objects;
create policy "Tenant QR: owner select"
on storage.objects
as permissive
for select
to authenticated
using (
  bucket_id = 'tenant-qrs' and auth.uid()::text = owner_id
);

-- Policy: permitir insert autenticado y restringir al bucket tenant-qrs
drop policy if exists "Tenant QR: insert" on storage.objects;
create policy "Tenant QR: insert"
on storage.objects
as permissive
for insert
to authenticated
with check (
  bucket_id = 'tenant-qrs'
);

-- Policy: permitir delete/update solo al owner
drop policy if exists "Tenant QR: owner modify" on storage.objects;
create policy "Tenant QR: owner modify"
on storage.objects
as permissive
for update, delete
to authenticated
using (
  bucket_id = 'tenant-qrs' and auth.uid()::text = owner_id
);
