---
ID: PBI-0012
Title: Crear instructivo de acceso a endpoints para el frontend
Status: Proposed
Priority: P1
Owner: TBD
Estimate: 1d
Created: 2026-01-18
Tags: docs, frontend, api
---

## Descripción
Documentar cómo el frontend debe autenticar y consumir los endpoints públicos y protegidos (incluyendo flujo de QR, superadmin provisioning y endpoints tenant-scoped). Incluir ejemplos de requests, headers, tokens y URLs.

## Acceptance Criteria
- [ ] `docs/endpoints_frontend.md` actualizado con ejemplos y cURL
- [ ] Frontend team sign-off (comentario o PR)

## Notes / Additional
- This task is linked from `PBI-0011` which will validate DB/migrations before documenting contracts.
- Ensure `endpoints_doc.json` is synchronized with router definitions and include an OpenAPI export sample.

## Steps
1. Extraer contratos de routers y validar rutas en `endpoints_doc.json`.
2. Escribir ejemplos de autenticación (Bearer, cookie) y de uso de QR.
