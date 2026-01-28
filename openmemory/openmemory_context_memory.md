# Resumen .github/context (automático)

Se ha leído y consolidado el contenido de los archivos en `.github/context` y se crea esta memoria de proyecto para referencia rápida.

## Archivos leídos

- `.github/context/context.md`
  - Contiene el propósito del proyecto, stack (FastAPI + SQLAlchemy 2.x + Pydantic v2), variables clave, estado actual (13 Ene 2026) y pendientes inmediatos (TenantMiddleware, provisioning).
- `.github/context/context.instructions.md`
  - Instrucciones sintetizadas sobre arquitectura, seguridad y tareas prioritarias: JWKS, TenantMiddleware, endpoints de provisioning.
- `.github/context/context.full.instructions.md`
  - Contexto completo con decisiones estratégicas, SQL de provisioning, storage, tests y recomendaciones operativas.

## Hallazgos clave

- Multi‑tenancy por `schema-per-tenant` con `search_path` por request es la decisión arquitectónica central.
- JWKS y la RPC `public.create_store_tenant(...)` ya existen; faltan integrar `TenantMiddleware` y dependencias de JWT en el backend.
- Variables `.env` críticas: `TENANT_HOST_MAP_JSON`, `TENANT_ORIGINS_JSON`, `SUPABASE_JWKS_URL`, `MASTER_DATABASE_URL`.
- Recomendaciones para el SQL de inicialización: parchear `backend/tests/db_init/01_schema.sql` para compatibilidad entre Postgres 15/17.

## Memoria (project_info)

- **Title:** [ProjectFact] Contexto — `.github/context` files
- **Content:** Resumen consolidado de la información en `.github/context` que documenta la arquitectura, decisiones de seguridad, estado del provisioning SQL, y pasos pendientes. Recomienda implementar `TenantMiddleware`, `JWKSManager`, y el endpoint de provisioning `/api/super-admin/stores`.
- **Why:** Evitar repetir diagnóstico y acelerar nuevas tareas de desarrollo.
- **Git metadata:**
  - repo: RootWaveAgency/backend-setoi
  - branch: feature-supabase
  - commit: 277c667154c4ef2efaa9099cc31c57108b5477eb

## Seguridad
No se hallaron secretos en los archivos leídos. Se recomienda no almacenar `SUPABASE_SERVICE_ROLE_KEY` u otras claves en la memoria; documentarlas en `.env.example` y en el archivo de configuración correspondiente.
---


## Actualización breve (17 Ene 2026)

- Confirmado y documentado en `openmemory.md`: la sección `volumes:` en `docker-compose.yml` declara `pgdata` y el servicio `db_local` lo monta en `/var/lib/postgresql/data`.
- Motivo: persistencia de datos entre reinicios y claridad en el entorno de desarrollo.
Archivo generado automáticamente por la acción del agente el 17 Ene 2026.
