GASTROPOS-Pro — Plan General (MVP → SaaS)

1. Visión y objetivo
- Propósito: Construir un sistema POS offline-first para restaurantes que funcione inicialmente como MVP local y luego evolucione a una plataforma SaaS multi-tenant con subdominios por cliente.
- Éxito: Validación en al menos 1 negocio real durante periodo piloto (operaciones diarias), reducción de errores operativos y feedback para mejoras; luego expansión comercial a múltiples clientes.

2. Fases del proyecto
- Fase 0 — Preparación (1-2 semanas): definir APIs mínimas, infra dev, archivo `.env`, y pruebas básicas en SQLite.
- Fase 1 — MVP (6-10 semanas): POS local (PWA), sincronización básica, inventario/recetas, vista cocina, impresión de tickets, facturación básica (soporte para DIAN vía módulo separado), y autenticación simple. Despliegue en entorno staging.
- Fase 2 — Harden & SaaS (8-12 semanas): migración a Postgres, multi-tenant, subida a infra cloud (Docker→Kubernetes opcional), seguridad avanzada (hash + JWT + roles), integración con pasarelas de pago y DIAN en producción.
	- Nota: En esta fase se planifica integrar Alembic para gestión de migraciones de esquema.
- Fase 3 — Escalado y características avanzadas (continuo): métricas/observabilidad, workers y colas, cache, integración contable, OCR y visión (opcional), marketplace de integraciones.

3. Arquitectura propuesta (resumen)
- Frontend: PWA (React o Vue) con IndexedDB (Dexie.js/RxDB) y Service Workers para offline-first.
- Realtime: Node.js + Socket.io (o WebSocket gateway) para KDS (pantalla cocina) y notificaciones en vivo.
- Backend core: Python + FastAPI para lógica de negocio, facturación y APIs REST/GraphQL.
- Persistencia: Desarrollo con SQLite; producción con PostgreSQL por inquilino lógico (multi-tenant), backups regulares.
- Integraciones: Gateway de pagos, impresión de tiquetes (ESC/POS), DIAN (factura electrónica), contabilidad externa.
- Orquestación: Docker para todos los componentes; `docker-compose` para dev; Kubernetes/Cloud Run para SaaS en producción.

4. Seguridad y cumplimiento
- Contraseñas: hashing con `argon2` o `bcrypt` (no texto plano).
- Autenticación: JWT (access + refresh) con expiraciones y revocación; RBAC por roles (`admin`, `cajero`, `cocinero`, `mesero`).
- Transporte: HTTPS/TLS obligatorio en producción; HSTS y configuración segura de cabeceras.
- Pagos: cumplir requisitos PCI-DSS si se procesan tarjetas en servidores propios; preferir tokenización y pasarelas externas.
- Facturación: cumplir DIAN (Colombia) — generación y transmisión de comprobantes electrónicos según normativa.
- Auditoría: logging y trazabilidad de eventos (quién hizo qué y cuándo).
- Backups: cifrado en reposo para backups y datos sensibles.

5. Offline-first y sincronización
- Estrategia: PWA almacena catálogo y pedidos en IndexedDB; al recuperar conectividad, el cliente llama a `POST /sync` que aplica cambios al servidor y resuelve conflictos simples (timestamp y política "last-writer-wins" por defecto, con opciones manuales para casos críticos).
- Reconciliación: colas y workers en backend para procesar lotes de sincronización y normalizar datos.

6. Endpoints mínimos para MVP
- `POST /auth/login` — autenticación básica (dev).
- `GET /products` — catálogo.
- `GET /products/{id}` — detalle.
- `POST /orders` — crear orden (local y sync).
- `GET /orders/{id}` — consultar orden.
- `POST /orders/{id}/items` — agregar items.
- `POST /orders/{id}/pay` — marcar pagada / generar comprobante.
- `GET /kitchen/pending` — vista KDS.
- `POST /sync` — sincronización offline → servidor.
- `GET /reports/today` — reporte diario.

7. Integraciones prioritarias
- Impresora ESC/POS (tiketera).
- Pasarela de pagos (PSE / Stripe / PayU u otra local).
- Facturación electrónica DIAN (módulo separado, cola para envíos/firmas).
- Contabilidad export (CSV, integración API si existe).

8. QA, pruebas y observabilidad
- Tests unitarios y de integración con `pytest` y `TestClient` de FastAPI.
- Pruebas e2e para flows críticos (crear orden, pagar, sync).
- Monitoreo: Prometheus + Grafana (o servicios gestionados), logs centralizados (ELK/Cloud Logging).

9. CI/CD y despliegue
- Pipeline: lint → tests → build image → deploy staging → deploy prod (aprobación manual).
- Artefactos: imágenes Docker etiquetadas por `git sha` y `semver`.

10. Entregables y métricas de éxito
- Entregables: repositorio con tests, `Dockerfile(s)`, `docker-compose`, documentación de API (OpenAPI), scripts de migración, y plan de onboarding.
- Métricas: tasa de adopción piloto, uptime >= 99% (SLA objetivo), tiempo medio de sincronización (ms/s), latencia de API, tiempo medio de resolución de incidencias.

11. Riesgos y mitigaciones
- Riesgo: inconsistencias por sync offline. Mitigación: buenas estrategias de conflicto y visibilidad en UI para revisiones manuales.
- Riesgo: cumplimiento DIAN complejo. Mitigación: aislar facturación en un módulo separado y probar con entornos DIAN sandbox.
- Riesgo: procesamiento de pagos. Mitigación: delegar a pasarelas certificadas.

12. Próximos pasos inmediatos (primer sprint)
- Definir contracto API mínimo y ejemplos.
- Implementar PWA básica con IndexedDB y `POST /sync` stub.
- Harden mínimo: hashing de contraseñas y TLS en staging.
- Preparar entorno Docker + `docker-compose` para desarrollo.
 - Migrar modelos a SQLAlchemy 2.0 manualmente (revisión modelo por modelo). Esta migración será realizada manualmente por el mantenedor/revisor para asegurar correspondencia con la lógica de negocio.
 - Planificar e integrar Alembic posteriormente para gestionar migraciones de forma reproducible (se integrará durante Fase 2).
