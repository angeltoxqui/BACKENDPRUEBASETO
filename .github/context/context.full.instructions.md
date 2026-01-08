Contexto completo del proyecto GASTROPOS-Pro

Resumen ejecutivo:
- Producto: POS offline-first para restaurantes, MVP local y posterior evolución a SaaS multi-tenant.
- País objetivo: Colombia (cumplimiento DIAN para facturación electrónica).

Decisiones estratégicas:
- Offline-first: PWA con IndexedDB para operación sin conectividad.
- Arquitectura híbrida: Frontend PWA + Realtime gateway (Node.js) + Backend core (FastAPI).
- Infraestructura: Desarrollo con Docker; producción en cloud (contenedores), plan para Kubernetes si escala.

Requisitos funcionales clave:
- POS: creación/edición de órdenes, reasignación, tickets físicos y virtuales.
- Cocina (KDS): vista de pendientes, tiempos y priorización.
- Inventario & Recetas: control por insumos y decremento automático por ventas.
- Facturación: integración DIAN y generación de comprobantes electrónicos.
- Reportes: finanzas diarias, movimientos, ranking de productos.

Usuarios y escala inicial:
- Usuarios iniciales por local: ~10 concurrentes.
- Escala objetivo: multi-tenant con subdominios por cliente para gestionar múltiples restaurantes desde una sola plataforma.

Seguridad y cumplimiento (resumen):
- Contraseñas: `argon2` o `bcrypt` (sin almacenamiento en texto claro).
- Autenticación: JWT (access + refresh), expiraciones, revocación y RBAC por roles.
- Transporte: TLS/HTTPS obligatorio; HSTS en producción.
- Pagos: cumplir PCI-DSS si se procesan tarjetas en servidores propios; preferir pasarelas tokenizadas.
- Facturación: DIAN (usar sandbox para pruebas, producir acuerdos para producción).
- Auditoría: logging de acciones críticas y trazabilidad.

Offline sync y reconciliación:
- Modelo: cliente almacena datos en IndexedDB; sincronización por lotes con `POST /sync`.
- Conflictos: política default "last-writer-wins" y resolución manual para pedidos/finanzas críticos.
- Workers: backend con colas para procesar sincronizaciones y envíos a DIAN.

Integraciones HW y SW:
- Impresoras ESC/POS.
- Pasarelas de pago (PSE / PayU / Stripe u otra local).
- Contabilidad (export CSV / API).
- Integración con servicios de mensajería para bots (Telegram/WhatsApp) para recolección de datos de facturación.

Operaciones y despliegue:
- Dev: `docker-compose` para reproducibilidad local.
- Staging/Prod: imágenes Docker + orquestador; backups automáticos; monitoreo y alertas.

Documentación y gobernanza:
- Mantener `context.instructions.md` (resumen) y `context.full.instructions.md` (este archivo) sincronizados.
- Todas las decisiones regulatorias y de seguridad deben registrarse aquí y en el `copilot-instructions.md`.

---

## ESTADO ACTUAL: FASE 1 - Refactor a Multi-Tenant SaaS con Supabase (Enero 2026)

**Transición completada:**
- De MVP local SQLite → SaaS multi-tenant con PostgreSQL (Supabase)
- Backend ahora soporta múltiples tiendas por subdominio
- Plan documentado en `.github/plans/supabase-endpoints-plan.md`

**Decisiones confirmadas y en implementación:**
1. **Multi-tenencia:** schema-per-tenant en PostgreSQL, una DB con múltiples schemas
2. **Tenant ID:** formato numérico 6 dígitos (`tenant_000001`, `tenant_000002`, etc.)
3. **Resolución de tenant:** por `Host` (subdominio) usando mapeo JSON en `.env`
4. **CORS:** dinámico desde JSON (sin regex), permitir/denegar por tenant
5. **Autenticación:**
   - Owners/Superadmin: JWT de Supabase Auth
   - Employees: QR login (token UUID), JWT propio backend (8h expiry)
6. **Storage:** Supabase Storage, bucket `tenant-qrs` con prefijo por tenant
7. **QR:** UUID token almacenado en `employees.qr_token`, expira 90 días, regenerable por admin

**Variables de entorno (`.env.example`):**
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWKS_URL`, `JWKS_CACHE_TTL`
- `TENANT_ORIGINS_JSON`, `TENANT_HOST_MAP_JSON`, `BASE_DOMAIN`, `ALLOWED_HOSTS`
- `JWT_SECRET`, `JWT_EXP_HOURS`, `QR_BUCKET`, `QR_EXPIRY_DAYS`

**Próximas tareas (FASE 1 - Enero 2026):**
1. Actualizar `backend/app/core/config.py` con campos Supabase/tenant
2. Crear `TenantMiddleware` en `backend/app/core/middleware/tenant.py`
3. Ajustar CORS + TrustedHost en `backend/main.py`
4. Modificar `get_db()` en `backend/app/database.py` para `search_path`
5. Crear tests básicos (CORS, tenant routing)

**Fases siguientes:** FASE 2-5 documentadas en `.github/plans/supabase-endpoints-plan.md`
