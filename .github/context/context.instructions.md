Proyecto: GASTROPOS-Pro

Resumen:
- Propósito: Plataforma POS offline-first para restaurantes — desarrollar un MVP operativo en un negocio real y luego evolucionar a una plataforma SaaS multi-tenant con subdominios por cliente.
- Alcance: Backend (APIs, lógica de negocio, persistencia, facturación), Frontend (PWA/HTML iniciales, vistas POS, cocina, admin), Integraciones (pasarelas de pago, DIAN, impresoras), Infra (Docker/CICD, despliegue en cloud).

Estructura del repositorio:
- `manage.py`, `pyproject.toml`, `requirements.txt`: configuración general.
- `backend/`: aplicación FastAPI y módulo `app/` con `database.py`, `models.py`, `schemas.py`, y `main.py` con endpoints.
- `frontend/`: páginas estáticas: `login.html`, `pos.html`, `cocina.html`, `admin.html`, `reportes.html`. Futuro: migración a PWA/SPA con IndexedDB.

Decisiones clave y contexto operativo:
- MVP vs SaaS: Iniciar con MVP local (offline-first) para validar en negocio real; plan para migrar a SaaS multi-tenant.
- Localidad: Colombia — cumplir DIAN para facturación electrónica en producción; considerar regulaciones locales.
- Base de datos actual: SQLite para desarrollo (`backend/app/database.py`), migrar a PostgreSQL para producción SaaS.
- Usuarios iniciales: ~10 concurrentes en un establecimiento; diseño para escalar a múltiples restaurantes mediante multi-tenancy.

Requerimientos funcionales (resumen):
- POS / Toma de pedidos: creación y edición de órdenes, impresión de tickets, vista mesero móvil.
- Cocina (KDS): listado de pendientes, tiempos, prioridades.
- Inventario y recetas: decremento automático por ventas, control de stock y mermas.
- Facturación y pagos: integración con pasarelas y módulo DIAN para emisión electrónica.
- Reportes: reportes diarios, movimientos, dashboard financiero.

Seguridad y cumplimiento (decisiones actuales):
- Nivel de seguridad: alto (requerido).
- Recomendaciones técnicas: `argon2` o `bcrypt` para contraseñas; JWT (access+refresh) con revocación; RBAC por roles (`admin`, `cajero`, `cocinero`, `mesero`); TLS obligatorio; cifrado en reposo para datos sensibles; logging/auditoría; pentesting antes de producción.
- Pagos: si se procesan tarjetas, cumplir PCI-DSS; preferir tokenización por pasarelas externas.
- Facturación: cumplir requisitos DIAN (Colombia) — usar entorno sandbox de DIAN para pruebas.

Offline-first y sincronización:
- Estrategia: Frontend PWA guarda datos en IndexedDB; `POST /sync` en backend para reconciliación; política de conflictos: por defecto "last-writer-wins" y opción de resolución manual para casos críticos.

Integraciones y hardware:
- Impresora ESC/POS (tiketera), pasarelas de pago (PSE/Stripe/PayU), contabilidad (export CSV/API), DIAN (factura electrónica), posibles integraciones con TPV local.

Operación y despliegue:
- Desarrollo: Docker + docker-compose para reproducibilidad.
- Producción: imágenes Docker + orquestador (Kubernetes/Cloud Run) según escala; backups periódicos; monitoreo y alertas.

Archivos clave y responsabilidad:
- `backend/main.py`: endpoints, modelos y lógica principal (actualmente monolítico).
- `backend/app/database.py`: conexión DB (actual: SQLite).
- `backend/app/models.py` y `schemas.py`: modelos y schemas Pydantic.
- `frontend/` : vistas estáticas y PWA futuro.

Cómo usar este archivo:
- Es la fuente de contexto que el agente utilizará para generar propuestas, checklists, parches o recomendaciones.
- Mantener actualizado con decisiones de arquitectura, cambios regulatorios (DIAN) y requisitos de negocio.

---

## ESTADO ACTUAL: FASE 1 - Multi-Tenant + Supabase (Enero 2026)

**Proyecto evolucionado a SaaS multi-tenant con Supabase:**
- Stack: FastAPI + SQLAlchemy v2 + Pydantic v2 + PostgreSQL (Supabase) + Supabase Auth
- Enfoque: Schema-per-tenant con resolución automática por subdominio
- Variables de entorno: JSON para mapeos dinámicos (TENANT_ORIGINS_JSON, TENANT_HOST_MAP_JSON)

**Decisiones confirmadas (próximas a implementar):**
1. Multi-tenencia: schema-per-tenant (`tenant_000001`, `tenant_000002`, etc.)
2. Owner creado vía Supabase Admin API (service_role key)
3. Employees: login por QR (token UUID, expira 90 días)
4. CORS: dinámico desde JSON, sin regex
5. Tenant routing: por `Host` (subdominio) → búsqueda en TENANT_HOST_MAP_JSON
6. JWT backend: propio para empleados (8h expiry), Supabase JWT para owners/superadmin
7. QR: generado por backend, subido a Supabase Storage (tenant-qrs/{tenant_id}/qr/)

**Próximas tareas (FASE 1):**
- Actualizar `backend/app/core/config.py` con variables Supabase/tenant
- Crear `TenantMiddleware` en `backend/app/core/middleware/tenant.py`
- Ajustar CORS + TrustedHost en `backend/main.py`
- Modificar `get_db()` para `search_path` por tenant
- Tests básicos (CORS, tenant routing)

Ver plan completo: `.github/plans/supabase-endpoints-plan.md` (sección "FASES DE IMPLEMENTACIÓN")

Proyecto: GASTROPOS-Pro

Resumen:

- Propósito: Punto central para una solución POS para restaurantes que integra backend en FastAPI y frontend estático (HTML) por ahora.
- Alcance: Backend (APIs, modelos, persistencia), Frontend (páginas POS, login, reporte), despliegue (Docker/CICD futuro).

Estructura del repositorio:

- `manage.py`, `pyproject.toml`, `requirements.txt`: configuración general.
- `backend/`: aplicación FastAPI y módulo `app/` con `database.py`, `models.py`, `schemas.py`.
- `frontend/`: páginas estáticas: `login.html`, `pos.html`, `cocina.html`, `admin.html`, `reportes.html`.

Contexto operativo:

- Entorno de desarrollo: Windows (actual), objetivo soportar Linux en despliegue con Docker.
- Base de datos: revisar `backend/app/database.py` para tipo de motor (SQLite/Postgres/otro).
- Autenticación y seguridad: definir en backend y exponer endpoints para el frontend.

Cómo usar este archivo:

- Contiene el contexto que el agente debe conocer antes de proponer cambios o recomendaciones.
- Mantener actualizado conforme evolucionen estructura, dependencias y decisiones de arquitectura.
