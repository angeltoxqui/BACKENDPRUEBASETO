---
Title: Supabase Skill (Integración y Operaciones)

Purpose:
- Facilita tareas relacionadas con Supabase: vinculación de proyectos, extracción/aplicación de esquema, migraciones, probing JWKS, y provisión de tenants.
- Integra con la arquitectura del repo: backend FastAPI + schema-per-tenant + provisioning RPC en `public`.

When to use:
- Preparar o sincronizar esquema remoto (`supabase db pull` / `db push`).
- Crear y revisar migraciones antes de enviarlas a CI.
- Ejecutar provisioning de tenants desde el backend (RPC `public.create_store_tenant(...)`).
- Comprobaciones rápidas (JWKS, REST/OpenAPI) para diagnóstico.

Responsibilities / Procedure:
- Prerequisites:
  - `SUPABASE_URL` y variables DB en `.env` o en el secreto de CI.
  - `SUPABASE_SERVICE_ROLE_KEY` únicamente en CI/secret manager (NO en el repo).
  - Supabase CLI instalado y autenticado (`supabase login`).

- Linking project:
  1. `supabase login`
  2. `supabase link --project-ref <PROJECT_REF>`
  - Outcome: crea `.supabase` metadata y deja el proyecto listo para `db pull`.

- Pull remote schema (local dev):
  - `supabase db pull`
  - Revisar los diffs/archivos de migración generados.

- Create migration:
  - `supabase migration new <nombre_migracion>`
  - Editar la migración generada siguiendo las convenciones del repo (idempotencia mínima, nombres descriptivos).

- Apply migrations to remote (use CI / with care):
  - `supabase db push`
  - Recomendación: ejecutar en staging primero y hacer backup previo.

- JWKS / Auth probing:
  - `python scripts/supabase_probe.py` (usa `SUPABASE_JWKS_URL` para validar JWKS cache)
  - Asegurar que `JWKS_CACHE_TTL` en `Settings` coincide con el comportamiento de `backend/app/core/security.py`.

- Provisioning (super-admin flow):
  - Provisiones de tenant deben realizarse desde backend mediante RPC `public.create_store_tenant(...)` o mediante migraciones controladas.
  - Nunca exponer `service_role` key en la respuesta ni en el repo.

Troubleshooting notes:
- Compatibilidad PG: `sql/provisioning/base_setup.sql` puede contener instrucciones de PG17; parchear o condicionar para PG15 en CI local.
- Si una consulta devuelve metadatos ambiguos (p.ej. constraint_name duplicado entre esquemas), prefiera joins que incluyan `constraint_schema` o use `pg_catalog` schema-qualified queries.

Security / Guardrails:
- Guardar secretos solo en el gestor de secretos de CI; nunca commitear `service_role` key.
- Preferir `supabase db push` a través de CI con control de acceso y backups.
- Para cambios de emergencia remotos crear migración explícita y ejecutar en pipeline con aprobación.

Useful commands summary:
- `supabase login`
- `supabase link --project-ref <PROJECT_REF>`
- `supabase db pull`
- `supabase migration new <name>`
- `supabase db push`
- `python scripts/supabase_probe.py`

Namespace / Tags:
- namespace: `supabase`
- tags: `db`, `migrations`, `provisioning`, `jwks`, `cli`

Maintenance:
- Mantener `scripts/supabase_probe.py` en sincronía con `backend/app/core/security.py`.
- Añadir pruebas que validen diffs de `db pull` como cheques de integración (dry-run) si procede.

---
