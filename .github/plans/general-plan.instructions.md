---
GASTROPOS-Pro — Plan General (MVP → SaaS) — reescrito para stack actual

Resumen
-------
Plan alineado con decisiones técnicas actuales: FastAPI, Pydantic v2 (pydantic-settings), SQLAlchemy 2.x y Supabase (Auth + PostgreSQL schema‑per‑tenant). Objetivo inmediato: backend FastAPI multi‑tenant por schema, seguro y con código de negocio sin awareness de tenant.

Estado actual (13 Ene 2026)
- Seguridad: validación de JWT Supabase vía JWKS (RS256) ya está implementada.
- DB: `DATABASE_URL`/`MASTER_DATABASE_URL` ya están expuestas en Settings; `get_db()` es dependency generator y soporta `search_path` por request.
- Testing: se arreglaron bloqueos de pytest por hooks deprecated y se endurecieron tests para entornos SQLite vs Postgres.

1. Visión y objetivo
- Entregar un backend FastAPI SaaS multi‑tenant (schema‑per‑tenant) con APIs estables, seguridad centralizada (JWKS) y pruebas que garanticen aislamiento entre tenants.

2. Fases principales (resumidas)
- Fase 0 — Preparación (env, acceso Supabase, bootstrap SQL): validar JWKS, crear tenant template (completado para demo).
- Fase 1 — Seguridad y middleware (2 semanas): implementar `JWKSManager`, `get_current_user`, `get_current_superadmin`, `TenantMiddleware`, y `get_db()` que fija `search_path` por request.
- Fase 2 — Provisioning y routers (2 semanas): `POST /api/super-admin/stores` (RPC `public.create_store_tenant`), refactor routers para usar dependencias.
- Fase 3 — Core APIs (3-5 semanas): inventory, products, orders, tables, cashier con tests e2e.
- Fase 4 — Harden & Ops (2-4 semanas): Alembic por schema, CI/CD, secret management, observabilidad.

3. Principios técnicos
- Pydantic v2: `ConfigDict`/`model_config`, `pydantic-settings` para carga de `.env`.
- SQLAlchemy 2.x: `sessionmaker`, patrón `with Session() as session`, `Session.info` y ejecución explícita de `SET search_path` por request.
- Supabase Auth: validar JWT via JWKS (RS256). No emitir tokens Supabase con `SECRET_KEY` local.
- Tenants: schema‑per‑tenant; `public.tenants` y `public.tenant_users` como fuente de verdad para metadata y mappings.

4. Implementación segura de `search_path`
- Resolver tenant en middleware (Host o claim `tenant_id`).
- En `get_db()` abrir `Session()` y ejecutar inmediatamente la instrucción SQL parametrizada para fijar `search_path`:
	```python
	session.execute(text("SELECT set_config('search_path', :sp, true)"), {"sp": f"{tenant_schema},public"})
	session.commit()
	```
- Validar/whitelist el `tenant_schema` contra `public.tenants` antes de usarlo.

5. Seguridad y dependencias reutilizables
- `JWKSManager` con TTL para cachear claves JWKS.
- `get_current_user()` devuelve claims del token validado.
- `get_current_superadmin()` verifica en `public.superadmins`.

6. Testing y QA
- Unit tests: validación de tokens, parsing de tenants.
- Integration: dos schemas con datos diferenciados y pruebas de aislamiento.

7. Entregables por sprint
- Sprint 1: `security.py` (JWKSManager), tests unitarios.
- Sprint 2: `TenantMiddleware`, `get_db()` con `search_path`, registrar middleware en `main.py`.
- Sprint 3: Provisioning endpoint y routers refactorizados.
- Sprint 4: Core APIs + e2e.
- Sprint 5: Alembic, CI/CD, producción.

8. Riesgos críticos
- Tokens sin `tenant_id`: resolver con `public.tenant_users` mapping.
- Uso inseguro de `search_path`: mitigar con whitelist y validación previa en master DB.
- Exposición de `SUPABASE_SERVICE_ROLE_KEY`: usar vault y no loguear.

9. Próximos pasos inmediatos
- Implementar `TenantMiddleware` (resolver `tenant_schema` por Host y/o header en dev) y CORS/TrustedHost dinámicos según `TENANT_*_JSON`.
- Añadir whitelist/validación del `tenant_schema` contra `public.tenants` antes de fijar `search_path`.
- Estabilizar `uv run pytest -q` (verde) antes de avanzar a provisioning.

---

Actualización (15 Ene 2026)
---------------------------
- Estado: Se aplicaron varios cambios operativos para facilitar testing local y
	la migración a un flujo de CI más limpio.
- Cambios realizados:
	- `Settings` ahora carga por defecto `(.env, .env.docker)` y acepta
		`SETTINGS_ENV_FILE` para forzar otro archivo de entorno cuando se necesite.
	- Se añadió soporte para el alias `DOCKER_TEST_MASTER_DATABASE_URL` que
		puede actuar como `MASTER_DATABASE_URL` en entornos de prueba (docker).
	- Tests: se dejó el balance entre unit/integración — unit tests usan
		SQLite por defecto; tests de integración usan `MASTER_DATABASE_URL`.
	- `manage.py`: simplificación de comandos de test — ahora `test` y `test-all`.
		(Se eliminaron `test-unit`, `test-integration` y el alias `all_test`).
	- `pytest.ini` registra el marker `integration` y el test crítico de
		tenancy fue marcado como tal y adaptado para leer el DSN desde Settings.

- Decisiones tomadas:
	- Mantener `.env` como fuente principal de configuración; usar `.env.docker`
		sólo para variables de testing (ej. DSN de Postgres local). `.env.docker`
		debe ser mínimo y no contener secretos de producción.
	- No usar `load_dotenv` en runtime: `get_settings()` es la única fuente para
		settings; se permite elegir el archivo con `SETTINGS_ENV_FILE`.

- Pendientes (prioridad):
	- Implementar `TenantMiddleware` (resolver tenant por Host/header). 
	- Implementar `JWKSManager` y dependencias `get_current_user`/
		`get_current_superadmin` en `backend/app/core/security.py`.

Estos cambios se aplicaron para facilitar pruebas locales con Postgres
efímero y para mantener las pruebas unitarias rápidas y deterministas.
