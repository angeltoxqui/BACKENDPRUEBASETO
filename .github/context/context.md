```markdown
# CONTEXT — SETOI (Backend) SaaS Multi-Tenant

Propósito del proyecto
- Evolución de MVP local POS a plataforma SaaS multi-tenant con subdominios por cliente.
- Aislamiento de datos por tenant (schema-per-tenant) y autenticación centralizada con Supabase.

Stack actual
- Backend: FastAPI + SQLAlchemy v2 + Pydantic v2
- DB: PostgreSQL en Supabase (schema-per-tenant)
- Auth: Supabase Auth (owners/superadmin) + QR login empleados (JWT propio backend)
- Storage: Supabase Storage (bucket `tenant-qrs`)
- Infra: Docker para dev; despliegue en VM GCloud con SSL

Nota importante (Opción A)
- El frontend **no** debe usar Supabase Data API (`/rest/v1`) directamente.
- El backend valida tokens Supabase por JWKS y ejecuta queries por conexión directa a Postgres.
- Si necesitas inspeccionar endpoints de PostgREST/RPC, usa el OpenAPI (server-side) en `docs/supabase-data-api-public.md`.

Multi-tenant (FASE 1)
- Resolución de tenant por subdominio (Host) usando mapeo en `.env`:
	- TENANT_HOST_MAP_JSON: host → tenant_id
	- TENANT_ORIGINS_JSON: orígenes CORS permitidos por tenant
- Middleware ajusta `search_path` a `<schema>,public` por request.

Datos
- `public`: tenants, superadmins, tenant_users, migration_history
- `tenant_XXXXXX`: employees, inventory, products, tables, orders, cashier

Variables clave (`.env.example`)
- SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_JWKS_URL, JWKS_CACHE_TTL
- TENANT_ORIGINS_JSON, TENANT_HOST_MAP_JSON, BASE_DOMAIN, ALLOWED_HOSTS
- JWT_SECRET, JWT_EXP_HOURS, QR_BUCKET, QR_EXPIRY_DAYS

Fases de implementación
- FASE 1: Settings, TenantMiddleware, CORS dinámico, search_path (en progreso)
- FASE 2: JWT Supabase (JWKS cache) + dependencias
- FASE 3: Provisioning `/api/super-admin/stores`
- FASE 4: QR + login empleados
- FASE 5: Tests integración + documentación

## Diagnóstico — `db-check`

Se añadió un script/chequeo (`manage.py db-check`) para validar rápidamente la conectividad
con `DATABASE_URL` y `MASTER_DATABASE_URL`. Aquí están las causas más frecuentes de los mensajes
que podrías ver y cómo resolverlos:

- "invalid percent-encoded token: \"$%uX234*tU\"":
  - Significado: el DSN contiene un valor (normalmente la contraseña) con caracteres especiales
    que no están correctamente codificados en URL. En URLs, el carácter `%` debe iniciar una
    secuencia de dos dígitos hexadecimales (`%20`, `%3A`, etc.). La cadena `%uX...` no es válida
    y el parser rechaza la URL.
  - Solución: reemplaza la contraseña en la URL por su versión percent‑encoded. Por ejemplo, en
    Python:

      - `from urllib.parse import quote_plus`
      - `pwd_enc = quote_plus('mi$p@ss/with?chars')`
      - usar `postgresql://user:{pwd_enc}@host:port/db`

    Alternativas: usar formato libpq (clave=valor) o variables de entorno separadas para las
    credenciales en lugar de incrustarlas en la URL.

- "failed to resolve host 'db.YOUR_PROJECT_REF.supabase.co': [Errno 11001] getaddrinfo failed":
  - Significado: el sistema operativo no pudo resolver el nombre DNS del host indicado (errno
    11001 en Windows = getaddrinfo failed). Causas típicas: nombre mal escrito, `YOUR_PROJECT_REF`
    no sustituido (placeholder), problemas de red/DNS o bloqueo por firewall/proxy.
  - Solución rápida:

    - Verifica que la variable tenga el host correcto (no un placeholder).
    - Desde la máquina, prueba `nslookup db.<tu_ref>.supabase.co` o `ping`/`tracert`.
    - Asegúrate de que tienes conexión a Internet y que no hay reglas de firewall que impidan
      resolución o salida al puerto indicado.

Notas operativas:
- `db-check` intenta usar `psycopg` (psycopg3) y, si no está disponible, `psycopg2`.
- El chequeo redacta la contraseña en los logs (muestra `***`) y clasifica el error por `SQLSTATE`
  si la biblioteca lo expone, para dar pistas sobre si es auth, DNS, límite de conexiones, etc.

Si quieres, puedo:
- Generar comandos concretos para codificar tu contraseña y actualizar `.env`.
- Probar `db-check` contra una URL de ejemplo que me pegues (con contraseña ya redacted).

``` # CONTEXT — SETOI (Backend) SaaS Multi-Tenant

Propósito del proyecto
- Evolución de MVP local POS a plataforma SaaS multi-tenant con subdominios por cliente.
- Aislamiento de datos por tenant (schema-per-tenant) y autenticación centralizada con Supabase.

Stack actual
- Backend: FastAPI + SQLAlchemy v2 + Pydantic v2
- DB: PostgreSQL en Supabase (schema-per-tenant)
- Auth: Supabase Auth (owners/superadmin) + QR login empleados (JWT propio backend)
- Storage: Supabase Storage (bucket `tenant-qrs`)
- Infra: Docker para dev; despliegue en VM GCloud con SSL

Nota importante (Opción A)
- El frontend **no** debe usar Supabase Data API (`/rest/v1`) directamente.
- El backend valida tokens Supabase por JWKS y ejecuta queries por conexión directa a Postgres.
- Si necesitas inspeccionar endpoints de PostgREST/RPC, usa el OpenAPI (server-side) en `docs/supabase-data-api-public.md`.

Multi-tenant (FASE 1)
- Resolución de tenant por subdominio (Host) usando mapeo en `.env`:
	- TENANT_HOST_MAP_JSON: host → tenant_id
	- TENANT_ORIGINS_JSON: orígenes CORS permitidos por tenant
- Middleware ajusta `search_path` a `<schema>,public` por request.

Datos
- `public`: tenants, superadmins, tenant_users, migration_history
- `tenant_XXXXXX`: employees, inventory, products, tables, orders, cashier

Variables clave (`.env.example`)
- SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_JWKS_URL, JWKS_CACHE_TTL
- TENANT_ORIGINS_JSON, TENANT_HOST_MAP_JSON, BASE_DOMAIN, ALLOWED_HOSTS
- JWT_SECRET, JWT_EXP_HOURS, QR_BUCKET, QR_EXPIRY_DAYS

Fases de implementación
- FASE 1: Settings, TenantMiddleware, CORS dinámico, search_path (en progreso)
- FASE 2: JWT Supabase (JWKS cache) + dependencias
- FASE 3: Provisioning `/api/super-admin/stores`
- FASE 4: QR + login empleados
- FASE 5: Tests integración + documentación
