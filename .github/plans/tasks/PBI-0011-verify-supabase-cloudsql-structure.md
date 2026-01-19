---
ID: PBI-0011
Title: Verificar DB Supabase y Cloud SQL construidas correctamente
Status: Proposed
Priority: P0
Owner: TBD
Estimate: 2d
Created: 2026-01-18
Tags: db, supabase, cloudsql, infra
---

## Descripción
Comprobar que las bases de datos (Supabase Postgres y Cloud SQL si aplica) tienen los schemas, funciones y datos de bootstrap (public, provisioning RPC, schema templates) correctamente aplicados.

## Acceptance Criteria
- [ ] `public.create_store_tenant` y `public.schema_migration_history` presentes en Supabase
- [ ] Schema demo (tenant_000001) contiene tablas esperadas
- [ ] Cloud SQL (si se usa) tiene las mismas estructuras y políticas RLS cuando corresponde

## Steps
1. Ejecutar script de verificación usando `psql` o clientes SQL.
2. Registrar diferencias y corregir scripts de provisioning si hace falta.
