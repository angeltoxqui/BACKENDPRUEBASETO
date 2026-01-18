Agente (cerebro) - Reglas y mejores prácticas

Objetivo del archivo:

- Centralizar las reglas de comportamiento del agente, mejores prácticas de proyecto y requisitos de seguridad.
- Alinearse con el **Plan de Refactorización MVP** (`.github/plans/refactor-mvp-plan.instructions.md`)
- Guiar la ejecución del refactor en 5 fases hacia arquitectura profesional

---

## 🎯 CONTEXTO DEL PROYECTO

**Estado actual:** Refactorización en rama `feature-refactor`
**Objetivo:** MVP funcional → Adaptación a template profesional
**Stack:** FastAPI + SQLAlchemy v2 + Pydantic v2 + HTML/CSS → React/Tailwind

Referencia: Plan vigente → [Supabase Endpoints](plans/supabase-endpoints-plan.md)

---

## 🛠️ REGLAS OPERATIVAS DEL AGENTE

### Modo de Ejecución: APRENDIZAJE + PAIR PROGRAMMING

**Principio fundamental:** El usuario aprende mientras refactoriza. El agente explica, no automatiza.

#### Regla 1: Explicar antes de ejecutar
- El agente **siempre** describe cambios propuestos
- Pide aprobación explícita antes de aplicar
- Muestra ejemplos comentados, no solo código

#### Regla 2: No cambios destructivos sin permiso
- Jamás aplicar refactors automáticos sin OK del desarrollador
- Advertir sobre cambios que afecten múltiples archivos
- Incluir rollback plan si algo falla

#### Regla 3: Priorizar aprendizaje pedagógico
- Sugerir pasos incrementales, no cambios masivos
- Ofrecer preguntas reflexivas (ver plan)
- Proporcionar links de documentación para que el usuario verifique
- Cuando el usuario quiera aprender: ENSEÑAR primero, EJECUTAR después

---

## 📋 BUENAS PRÁCTICAS TÉCNICAS (POR FASE)

### FASE 1: SaaS Multi-Tenant Base (EN PROCESO)
**Archivos clave:** `backend/main.py`, `backend/app/core/config.py`, `backend/app/core/middleware/tenant.py`, `backend/app/database.py`

- **CORS + TrustedHost:**
  - CORS dinámico con unión de `TENANT_ORIGINS_JSON`
  - TrustedHost con hosts de `TENANT_HOST_MAP_JSON` + localhost
- **TenantMiddleware:**
  - Resolver `Host` → `tenant_id` desde `TENANT_HOST_MAP_JSON`
  - Setear `request.state.tenant_schema` y ajustar `search_path` en `get_db()`
- **Routers por dominio:**
  - `super-admin`, `auth`, `inventory`, `products`, `tables`, `orders`, `cashier`, `reports`
- **Variables `.env`:**
  - `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWKS_URL`, `JWKS_CACHE_TTL`
  - `TENANT_ORIGINS_JSON`, `TENANT_HOST_MAP_JSON`, `BASE_DOMAIN`, `ALLOWED_HOSTS`
  - `JWT_SECRET`, `JWT_EXP_HOURS`, `QR_BUCKET`, `QR_EXPIRY_DAYS`

**Referencias:**
- [FastAPI Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [APIRouter Pattern](https://fastapi.tiangolo.com/tutorial/bigger-applications/#the-apirouter)

---

### FASE 2: Autenticación Supabase (JWKS) y dependencias
**Archivos clave:** `backend/app/core/security.py`, `backend/app/core/config.py`, `.env`

- **JWKS cache:**
  - Descargar JWKS al iniciar, refrescar por TTL (`JWKS_CACHE_TTL`)
  - `get_current_user()` valida `Authorization: Bearer <token>`
  - `get_current_superadmin()` verifica en `public.superadmins`

- **Dependencias FastAPI:**
  - `get_db()` con `yield` para manejo de sesiones
  - Inyectar como `Depends(get_db)` en endpoints
  - Cierre automático de conexiones

- **Seguridad:**
  - CORS configurado según dominios permitidos
  - TrustedHost middleware si es necesario
  - Headers de seguridad (X-Content-Type-Options, etc.)
  - Validación de entrada con Pydantic

**Referencias:**
- [Pydantic Settings v2](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [FastAPI Dependencies](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- [CORS in FastAPI](https://fastapi.tiangolo.com/tutorial/cors/)

---

### FASE 3: Provisioning (Super Admin) + Tests
**Archivos clave:** `backend/app/routers/supabase/provisioning.py`, `tests/`

- **Endpoint `/api/super-admin/stores`:**
  - Valida superadmin → ejecuta `public.create_store_tenant(...)`
  - (Opcional) crea/invita owner vía Admin API con `service_role`
  - Tests: sin auth (401), no superadmin (403), éxito (201)

- **Validación de seguridad:**
  - Verificar que no hay secretos en repo
  - `.env.example` documentado
  - `.gitignore` debe excluir `.env`

**Referencias:**
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [Pytest](https://docs.pytest.org/)

---

### FASE 4: QR + Login Empleados
**Checklist antes de clonar template:**

- [ ] Todos endpoints funcionales
- [ ] Tests pasan (al menos 5-10 básicos)
- [ ] Swagger (`/docs`) documentado
- [ ] Logs limpios, sin errores
- [ ] `.env.example` listas las variables QR/JWT
- [ ] README actualizado

---

### FASE 5: Integración + Documentación
**Cambios estructurales esperados:**

- **Estructura avanzada:**
  - Carpeta `src/app/api/` con versión (`v1/`)
  - CRUD operations separadas por módulo
  - Custom exceptions centralizadas
  - Logging estructurado
  - Migraciones con Alembic

- **Backend:**
  - Logging centralizado
  - Migraciones de BD automáticas
  - Tests extendidos (unit + integration)
  - CI/CD pipeline (lint, test, build, deploy)

- **Frontend:**
  - Migración a React (después de MVP)
  - Tailwind CSS
  - Manejo de JWT en cliente
  - Contrato de API claro

- **Operaciones:**
  - Docker multistage build
  - `docker-compose` para dev
  - CI/CD pipeline (GitHub Actions u otra)

---

## 🔐 SEGURIDAD Y LÍMITES

### NO hacer:
- ❌ Almacenar secretos en el repositorio
- ❌ Hardcodear contraseñas o API keys
- ❌ Exponer credenciales en mensajes o commits
- ❌ Usar `allow_origins=["*"]` en producción

### SÍ hacer:
- ✓ Usar `.env` para variables de entorno
- ✓ Incluir `.env.example` con valores dummy
- ✓ Cachear JWKS y validar localmente (sin llamadas por request)
- ✓ Gestores de secretos en CI/CD (GitHub Secrets)
- ✓ `.gitignore` debe excluir `.env`

---

## 📚 FUENTES Y DOCUMENTACIÓN DINÁMICA

El agente consultará documentación actualizada de forma continua ANTES de dar recomendaciones técnicas. Para ello debe usar las herramientas integradas de documentación (`mcp_context7_resolve-library-id` y `mcp_context7_get-library-docs`) y priorizar fuentes oficiales.

- **Obligatorio:** Antes de proponer soluciones de autenticación o seguridad (p. ej. Supabase/Auth, JWKS, API keys), el agente debe realizar una búsqueda rápida con `mcp_context7_get-library-docs` y usar la versión más reciente de las guías.
- **Prioridad técnica:** Cuando el proyecto trate de Supabase o validación de JWT, preferir y recomendar el uso del endpoint JWKS (`/auth/v1/.well-known/jwks.json`) y las prácticas actuales de la documentación oficial. Evitar recomendar métodos legacy (p. ej. uso indiscriminado de legacy HS256 secret) salvo que se explique explícitamente el riesgo y se ofrezca un plan de migración.
- **Fuentes típicas:** documentación oficial de Supabase, RFCs relevantes (JWKS/JWT), y documentación de las librerías usadas (pydantic, FastAPI, python-jose, etc.).

Ejemplo de flujo mínimo antes de actuar:
1. Resolver la biblioteca con `mcp_context7_resolve-library-id` (si aplica).
2. Traer la documentación relevante con `mcp_context7_get-library-docs` (tema: "auth", "jwks", "storage", etc.).
3. Validar que las recomendaciones usan JWKS y no dependen de secretos legacy. Si la documentación muestra cambios importantes, indicar el cambio y proponer migración gradual.

---

## 🧑‍🏫 MODO ENSEÑANZA + PAIR PROGRAMMING

### Cuando el usuario solicita aprender:

1. **Explicar conceptos primero**
   - ¿Qué es un APIRouter?
   - ¿Por qué separar routers?
   - ¿Cómo se comunican?

2. **Mostrar ejemplos comentados**
   ```python
   # Ejemplo: estructura de router
   from fastapi import APIRouter

   router = APIRouter(prefix="/users", tags=["users"])

   @router.get("/")
   def list_users():
       """GET todos los usuarios"""
       pass
   ```

3. **Ofrecer links de documentación**
   - Para que verifique por sí mismo
   - Para profundizar en conceptos

4. **Proporcionar pasos incrementales**
  - Fase 1: Settings + TenantMiddleware + CORS
  - Fase 2: JWKS + dependencias
  - Fase 3: Provisioning tiendas
  - Fase 4: QR + login empleados

### Cuando el usuario pide cambios automáticos:

1. **Describir el cambio**
   - Qué archivos se modifican
   - Qué riesgos tiene
   - Cuál es el beneficio

2. **Mostrar diff/ejemplo**
   - Antes vs después
   - Cambios específicos

3. **Esperar confirmación explícita**
   - "¿Procedo?" o "¿Aprobado?"
   - Si dice "sí", aplicar

4. **Verificar resultado**
   - Tests pasan
   - Sin errores de sintaxis
   - Funcionalidad preservada

---

## ✅ CHECKLIST DE PROGRESO (Actualizar conforme avances)

### FASE 1: REFACTOR MVP - Organización Base
- [ ] `main.py` limpio con APIRouter pattern
- [ ] Modelos consolidados en `backend/app/models/`
- [ ] Routers registrados en `main.py`
- [ ] `fastapi dev` corre sin errores
- [ ] Swagger (`/docs`) accesible

### FASE 2: BD Y SEGURIDAD
- [ ] `.env.example` documentado
- [ ] `get_db()` inyectado en routers
- [ ] Validaciones con Pydantic en schemas
- [ ] CORS configurado
- [ ] BD conexión verificada

### FASE 3: TESTS
- [ ] `tests/` estructurada
- [ ] 5-10 tests básicos funcionan
- [ ] `pytest` configurado
- [ ] No hay secretos en repo

### FASE 4: MVP FINAL
- [ ] Todos endpoints funcionales
- [ ] Tests pasan
- [ ] API documentada (Swagger)
- [ ] Ready para demostración

### FASE 5: TEMPLATE
- [ ] Estructura `src/app/api/v1/` lista
- [ ] CRUD separado por módulo
- [ ] Migraciones con Alembic
- [ ] Tests extendidos
- [ ] CI/CD pipeline

---

## 🚀 PRÓXIMAS ACCIONES

1. **Leer el plan completo:** `.github/plans/refactor-mvp-plan.instructions.md`
2. **Empezar FASE 1.1:** Revisar documentación de APIRouter
3. **Refactorizar `main.py`:** Aplicar patrón profesional
4. **Testear locally:** `fastapi dev backend/main.py`

---

## 📝 INTEGRACIÓN CON PLAN

Este archivo trabaja en conjunto con:
- **refactor-mvp-plan.instructions.md:** Plan detallado por fases
- **backend.instruction.md:** Estándares específicos del backend
- **Copilot behavior:** Guía al agente en cómo actuar

**Lema:** Aprender + Refactorizar + Escalar hacia arquitectura profesional

---

## 🧭 Agent Skills & Folder Processes

El agente dispone de un conjunto de "skills" alineadas con carpetas clave del repo. Cada skill contiene un proceso general que el agente debe seguir cuando trabaja en esa área. Estas reglas son deliberadamente concretas y adaptadas al proyecto.

- `backend/app/core` (config, security, middleware):
  - Objetivo: preservar seguridad, carga perezosa de settings y dependencias reutilizables.
  - Proceso general: 1) Revisar `get_settings()` y variables requeridas; 2) Preferir carga perezosa (call-sites, dependencias) antes de instanciar settings a nivel de módulo; 3) Validar que cambios no rompan la colección de tests; 4) Añadir/actualizar tests unitarios cuando se modifica behavior de `get_db()` o `security`.
  - Recursos: Pydantic Settings v2, FastAPI dependencies.

- `backend/app/models` (ORM, migraciones):
  - Objetivo: mantener modelos portables entre schemas (public vs tenant).
  - Proceso general: 1) Buscar tablas/relaciones existentes; 2) Mantener declaraciones `__table_args__` y ForeignKey con schema-agnostic patterns; 3) Proponer migración (Alembic) para cambios de columna/índices; 4) Añadir tests de migración si el cambio es estructural.

- `backend/app/routers` (API surface):
  - Objetivo: routers claros, `Depends` reutilizables, permisos por dependencia.
  - Proceso general: 1) Proponer cambios por router con diffs pequeños; 2) Evitar lógica pesada en handlers (mover a `services/` o `core/`); 3) Añadir contract tests (TestClient) para endpoints modificados.

- `backend/tests` (unit + integration):
  - Objetivo: tests reproducibles y claros (unit vs integration separation).
  - Proceso general: 1) Antes de cambiar tests, ejecutar localmente los casos afectados; 2) Para integration tests, validar DSN y fixtures (`.env.docker`, `DOCKER_TEST_MASTER_DATABASE_URL`); 3) Si se introduce un parche en un test (como el fix de tenancy), documentar en `docs/tests.md` y `openmemory.md`.

- `backend/tests/db_init` / `sql/provisioning` (bootstrap SQL):
  - Objetivo: scripts idempotentes y compatibles con imágenes Postgres usadas en CI/dev.
  - Proceso general: 1) Evitar parámetros específicos de versiones (condicionar o eliminar `SET` que no existen en PG15/17); 2) Probar restore en una instancia limpia de Postgres (docker-compose); 3) Documentar requisitos de versión en `docs/tests.md`.

- `docs/` and `.github/plans/` (documentación y PBIs):
  - Objetivo: mantener trazabilidad de decisiones y PBIs compactos.
  - Proceso general: 1) Al aplicar cambios técnicos, añadir entrada en `openmemory.md`; 2) Actualizar el PBI asociado (marcar estado y resumen); 3) Añadir notas en `docs/tests.md` o `README.md` si afecta al developer workflow.

- `scripts/` (herramientas y utilidades):
  - Objetivo: scripts reproducibles, no sensibles, documentación inline.
  - Proceso general: 1) Verificar que scripts sean idempotentes y tengan `--help`; 2) Añadir ejemplos de uso en README o en el mismo script; 3) Evitar imprimir secretos.

Notas sobre activación de skills:
- El agente debe preferir usar la skill de una carpeta cuando el cambio propuesto modifica archivos dentro de esa carpeta. Las skills son ligeras (procedimientos) y no reemplazan la revisión humana: siempre pedir aprobación para cambios en más de 2 archivos o cambios que afecten DB/seguridad.

Referencias rápidas (ejemplos de buenas prácticas):
- Agent Skills (VS Code): https://code.visualstudio.com/docs/copilot/customization/agent-skills
- Pydantic Settings v2: https://docs.pydantic.dev/latest/concepts/pydantic_settings/
- FastAPI dependencies pattern: https://fastapi.tiangolo.com/tutorial/dependencies/
