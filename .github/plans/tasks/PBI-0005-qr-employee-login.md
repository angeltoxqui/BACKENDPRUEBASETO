---
ID: PBI-0005
Title: QR generation + Employee login (login-qr)
Status: Proposed
Priority: P1
Owner: TBD
Estimate: 4d
Created: 2026-01-18
Tags: auth, qr, storage
---

## Descripción
Implementar servicio para generar QR para empleados, subir al bucket de Storage y endpoint `POST /api/auth/login-qr` que valide `qr_token` y emita JWT del backend para empleados.

## Acceptance Criteria
- [ ] Servicio `generate_qr_image()` produce bytes PNG y `upload_qr_to_storage()` devuelve URL pública (o signed URL) según política del bucket.
- [ ] Campo `employees.qr_token` y fecha de expiración gestionados por la API.
- [ ] `POST /api/auth/login-qr` valida token dentro del `tenant_schema` y emite JWT propio con `JWT_EXP_HOURS`.
- [ ] Tests: unidad para generación QR y subida simulada; integración para login-qr contra tenant demo.

## Definition of Done
- Servicios en `backend/app/services/qr.py` y router en `backend/app/routers/auth.py` implementados.
- Documentación de uso y variables `.env.example` actualizada (`QR_BUCKET`, `QR_EXPIRY_DAYS`).

## Steps
1. Implementar funciones `generate_qr_image(data: str) -> bytes` y `upload_qr_to_storage(tenant_id, employee_id, bytes)`.
2. Añadir endpoint `POST /api/auth/login-qr` que valide token en `tenant` y emita JWT.
3. Ajustar `openmemory.md` con link a este PBI.

## Links
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md` (QR + Login Empleados)
- Memoria relacionada: `openmemory.md` (sección QR + Login)
