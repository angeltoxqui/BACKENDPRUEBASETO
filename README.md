## 🚀 SETOI (backend)

Backend FastAPI para un POS SaaS multi-tenant. ⚙️

**Stack**

**Documentación**

**Plan vigente**

---

# SETOI (backend)

Backend FastAPI para un POS SaaS multi-tenant.

## 🧰 Stack
- FastAPI + SQLAlchemy v2 + Pydantic v2
- PostgreSQL en Supabase (schema-per-tenant: `tenant_000001`, `tenant_000002`, ...)
- Auth: Supabase Auth (owners/superadmin) + login empleados (QR / token) con JWT propio del backend
- Storage: Supabase Storage (bucket `tenant-qrs`)

## 📚 Documentación
- Contexto general: docs/CONTEXT.md
- Quick start: docs/QUICK_START.md
- Contrato de endpoints (FastAPI): docs/endpoints_frontend.md
- Endpoints de superadmin (FastAPI): docs/endpoints_super_admin.md
- Supabase Data API (PostgREST/RPC): docs/supabase-data-api-public.md
- Plan técnico: .github/plans/supabase-endpoints-plan.md

---

## ⚡ Desarrollo — Comandos rápidos

1) 🛠️ Crear y activar entorno virtual

```bash
python -m venv .venv
.venv\Scripts\activate
```

2) 📦 Instalar dependencias

```bash
pip install -r requirements.txt
```

3) 🔑 Variables de entorno

Copia .env.example a .env y rellena los valores necesarios. ⚠️ No subas `.env` al repositorio.

```bash
# Windows
copy .env.example .env
# Unix / macOS
cp .env.example .env
```

4) ✅ Comprobaciones y ejecución

```bash
# Verificar variables críticas
python manage.py check-imports

# Imprimir un valor concreto desde Settings
python -c "from app.core.config import get_settings; print(get_settings().QR_BUCKET)"

# Ejecutar tests
python manage.py test

# Levantar servidor en desarrollo
python manage.py runserver --reload
```

## 🔑 Variables importantes (.env)

- `DATABASE_URL` — URL Postgres (Supabase)
- `MASTER_DATABASE_URL` — URL DB master (opcional)
- `SUPABASE_URL`
- `SUPABASE_JWKS_URL`
- `SUPABASE_SERVICE_ROLE_KEY` (solo backend)
- `TENANT_HOST_MAP_JSON`, `TENANT_ORIGINS_JSON`, `BASE_DOMAIN`, `TENANT_HEADER`
- `JWT_SECRET`, `JWT_EXP_HOURS`


---

# 🚀 SETOI — Backend

> Backend FastAPI para un POS SaaS multi-tenant (schema-per-tenant). ✨

---

## Rápido — ¿cómo comenzar?

1. Clona el repositorio y crea un entorno virtual

```bash
git clone <repo-url>
cd backend-setoi
python -m venv .venv
.venv\Scripts\activate
```

2. Instala dependencias

```bash
pip install -r requirements.txt
```

3. Configura variables de entorno

Copia .env.example a .env en la raíz y completa los valores. NO comitees `.env`.

```bash
# Windows
copy .env.example .env
# Unix / macOS
cp .env.example .env
```

4. Verifica el entorno y ejecuta la app

```bash
# Validar variables críticas
python manage.py check-imports

# Ejecutar tests
python manage.py test

# Levantar servidor en desarrollo
python manage.py runserver --reload
```

---

## ¿Qué incluye este proyecto?

- FastAPI + SQLAlchemy v2 + Pydantic v2
- Autenticación principal: Supabase Auth (JWKS)
- Multi-tenancy: schema-per-tenant (cada tenant vive en su schema)
- Provisioning RPC en `public` para crear nuevos tenants (ver SQL en `sql/provisioning/`)

---

## Variables importantes (.env)

Lista reducida (para desarrollo). Para la lista completa ver `docs/ENV_VARS.md`.

- `DATABASE_URL` — URL Postgres (Supabase)
- `SUPABASE_URL`
- `SUPABASE_JWKS_URL`
- `SUPABASE_SERVICE_ROLE_KEY` (sólo backend)
- `TENANT_HOST_MAP_JSON`, `TENANT_ORIGINS_JSON`, `BASE_DOMAIN`
- `JWT_SECRET`, `JWT_EXP_HOURS`

QR / Storage
- `QR_BUCKET`
- `QR_EXPIRY_DAYS`
- `QR_EXPIRY_NOTICE_DAYS`
- `QR_BUCKET_ACCESS_KEY_ID`
- `QR_BUCKET_SECRET_ACCESS_KEY`
- `QR_BUCKET_ENDPOINT`

Vouchers / Buckets
- `VOUCHER_BUCKET`
- `VOUCHER_BUCKET_ACCESS_KEY_ID`
- `VOUCHER_BUCKET_SECRET_ACCESS_KEY`
- `VOUCHER_BUCKET_ENDPOINT`

---

## Desarrollo y notas útiles

- `manage.py check-imports` valida las variables críticas usando `get_settings()` (pydantic-settings).
- Configuración centralizada en `backend/app/core/config.py`.
- Seguridad: JWKS desde `SUPABASE_JWKS_URL` (implementación en `backend/app/core/security.py`).

---

## Más documentación

- Quick start ampliado: `docs/QUICK_START.md`
- Variables de entorno completas: `docs/ENV_VARS.md`
- Plan técnico: `.github/plans/supabase-endpoints-plan.md`

---

Si quieres, puedo generar un `.env.example` con valores dummy para facilitar onboarding.
