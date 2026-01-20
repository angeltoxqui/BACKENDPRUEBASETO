# Session Memory — 2026-01-19

- **Resumen corto:** Durante la sesión se aclaró que existen DOS DBs separadas: *Supabase* administra usuarios (Auth) y *Postgres/PostgREST* contiene los datos por tienda en schemas separados. El asistente mostró un sesgo inicial al mezclar responsabilidades; el usuario lo corrigió y solicitó que quede registrado.

- **Decisión de proyecto (fact):** Mantener la separación estricta: Supabase = Auth/usuarios; PostgREST (Postgres) = datos por tenant (schema-per-tenant). No unificar tablas/credenciales entre ambas DBs.

- **Preguntas hechas por el usuario (registradas):**
  1) ¿Compatibilidad con mi backend actual?
  2) ¿Sigue las especificaciones que deseamos?
  3) ¿Cómo lo actualizamos para que cumpla con lo requerido?
  4) ¿Cómo hacemos una migración para correr los cambios vía CLI? (proyecto ya linkeado)

- **Observaciones técnicas (a confirmar):**
  - El archivo `sql/supabase/public.schema.sql` contiene las tablas base en `public` (tenants, tenant_users, superadmins, schema_migration_history) — esto es un extracto de contexto.
  - `sql/postgres/base_setup.sql` en el repo define funciones, triggers y policies que el backend espera (`public.create_store_tenant`, `public.is_superadmin`, triggers para insumos, RLS en public, etc.).
  - El modelo actual `backend/app/models/superadmin.py` y la tabla `public.superadmins` estaban desalineados: el modelo espera `username/password_hash` mientras la tabla usa `user_id uuid`. La recomendación del equipo es que el backend se alinee para usar `user_id` (claim `sub` de Supabase) y tratar Supabase como fuente de identidad.

- **Compromiso del asistente:** Antes de aplicar cualquier migración o cambio destructivo, volveré a preguntar y confirmar cada decisión: destino de la migración (PostgREST DB vs Supabase), entorno (staging/production), y backup disponible. No ejecutaré cambios en producción sin autorización explícita del usuario.

- **Preguntas pendientes (necesito que respondas antes de ejecutar cambios):**
  - Confirmas que `Supabase` sólo gestiona usuarios (Auth) y que todas las migraciones de esquema/datos se aplicarán exclusivamente a la DB PostgREST indicada en `MASTER_DATABASE_URL`? (sí/no)
  - Preferís que el backend sea adaptado a `user_id` (recomendado) o que se modifique la tabla `public.superadmins` para mantener `username/password` localmente?

- **Acciones siguientes sugeridas:**
  1. Alinear `backend/app/models/superadmin.py` para usar `user_id` (uuid) y actualizar `get_current_superadmin()` para buscar por `user_id == claims['sub']`.
  2. Preparar SQL de migración mínimo para PostgREST DB (añadir/asegurar columna `user_id uuid` y crear índice único) si la tabla no la contiene.
  3. Ejecutar migración en staging vía `psql` o `supabase db query` y verificar `public.schema_migration_history`.
  4. Ejecutar tests de integración (provisioning + tenancy) y revisar RLS/policies.

- **Registro:** No se almacenaron secretos. Git branch activo al registrar: `feature-prepare-to-deploy`.

----

*Memoria creada por petición del usuario — 2026-01-19.*
