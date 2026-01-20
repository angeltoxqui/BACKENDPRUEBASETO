---
ID: PBI-0011
Title: Verificar DB Supabase y despliegue (Railway primary, Cloud SQL fallback)
Status: Proposed
Priority: P0
Owner: TBD
Estimate: 2d
Created: 2026-01-18
Tags: db, supabase, railway, infra
---

## Descripción
Comprobar que las bases de datos (Supabase Postgres y Cloud SQL si aplica) tienen los schemas, funciones y datos de bootstrap (public, provisioning RPC, schema templates) correctamente aplicados.

## Acceptance Criteria
- [ ] `public.create_store_tenant` y `public.schema_migration_history` presentes en Supabase
- [ ] Schema demo (tenant_000001) contiene tablas esperadas
 - [ ] Deployment target validated: Railway database service has expected schemas (preferred)
 - [ ] Cloud SQL (optional/fallback) has matching structures and RLS policies when used

## Tasks (prioritized)
1. Verificar y adaptar el comando `manage db_connection` existente para que puede verificar la conexión PostgreSQL usando el status de `mcp_railway-mcp-s_check-railway-status` (o `RAILWAY_DATABASE_URL` cuando corresponda). Asegurar que el comando no modifica `.env` local.
2. Revisar la base de datos en Supabase usando `mcp_supabase_apply_migration` en entorno de prueba y adaptar el backend para poder probar conexiones (dependencias y `get_db()` con `search_path`).
3. Revisar la carpeta `sql/provisioning/` — confirmar si sigue siendo necesaria, actualizar scripts (SQL) o marcarlos como obsoletos con nota.
4. Preparar un ejemplo de GitHub Actions que use el MCP de Railway para desplegar y ejecutar migraciones (ejecutar `railway` CLI en runner), y documentar el flujo en `docs/deployment_decision_railway.md`.
5. Evaluar y, si es necesario, proveer una `Dockerfile` para dockerizar el backend y documentar pasos de build/run (opcional para deploy en Railway vs Docker).
6. Generar documentación pública de endpoints para el frontend (ver `PBI-0012`) y enlazarla aquí.

## Steps
1. Ejecutar script de verificación usando `psql` o clientes SQL.
2. Registrar diferencias y corregir scripts de provisioning si hace falta.
3. Implementar y probar `manage db_connection --check-railway` (o equivalente) que use `mcp_railway-mcp-s_check-railway-status`.
4. Ejecutar `mcp_supabase_apply_migration` en entorno staging para verificar que las migraciones se aplican y que `public.schema_migration_history` se actualiza.
5. Revisar `sql/provisioning/*.sql` y actualizar o archivar según corresponda.
