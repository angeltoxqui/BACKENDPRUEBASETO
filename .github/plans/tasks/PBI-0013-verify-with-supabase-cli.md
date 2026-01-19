---
ID: PBI-0013
Title: Verificar DB y APIs con Supabase CLI
Status: Proposed
Priority: P1
Owner: TBD
Estimate: 1d
Created: 2026-01-18
Tags: supabase, cli, infra
---

## Descripción
Usar `supabase` CLI para inspeccionar la base de datos Remota (schemas, functions, policies), y para listar/validar los endpoints expuestos por PostgREST/RPC. Documentar comandos y cómo obtener OpenAPI si procede.

## Acceptance Criteria
- [ ] Comandos y outputs relevantes documentados
- [ ] OpenAPI/REST export verificado y almacenado en `docs/` como complemento

## Steps
1. Ejecutar `supabase db remote set` / `supabase db list` según entorno.
2. Exportar OpenAPI con `curl` o `supabase` comandos y guardar en `docs/`.
