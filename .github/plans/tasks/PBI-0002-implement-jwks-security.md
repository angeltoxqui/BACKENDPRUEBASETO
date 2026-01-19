---
ID: PBI-0002
Title: Implementar JWKSManager y dependencias de seguridad
Status: Completed
Priority: P0
Owner: TBD
Estimate: 3d
Created: 2026-01-18
Completed: 2026-01-18
Tags: security, jwks, tests
---

## Descripción
Implementar `JWKSManager` cacheado y las dependencias FastAPI reutilizables `get_current_user()` y `get_current_superadmin()` en `backend/app/core/security/`.

## Acceptance Criteria
- [ ] `JWKSManager` descarga y cachea JWKS desde `SUPABASE_JWKS_URL` con TTL configurable.
- [ ] `decode_supabase_token()` valida firma, `iss`, `aud` y `exp` y devuelve claims.
- [ ] `get_current_user()` extrae token `Authorization` y retorna claims en requests protegidos.
- [ ] `get_current_superadmin()` consulta `public.superadmins` usando `get_master_db()` y rechaza 403 para no-superadmins.
- [ ] Unit tests cubren validación de token (válido/expirado/kid desconocido) y la dependencia `get_current_superadmin()`.

## Definition of Done
- Código implementado en `backend/app/core/security/` y tests bajo `backend/tests/unit`.
- Documentación corta añadida en `docs/` o `backend/app/core/security/README.md`.
- `openmemory.md` referenciado: buscar "JWKS" / "ValidationError".

## Notes (session 2026-01-18)
- `JWKSManager` y `decode_supabase_token()` implementados; tests añadidos en `backend/tests/unit/test_jwks.py`.
- Inicialización en `backend/main.py` añadida para evitar instanciación de `Settings` en import time.

## Steps
1. Crear/editar `backend/app/core/security/jwks.py` con clase `JWKSManager` y métodos `get_key_for_kid()` y `validate_token()`.
2. Crear/editar `backend/app/core/security/deps.py` con `get_current_user()` y `get_current_superadmin()` que use `get_master_db()`.
3. Añadir tests unitarios en `backend/tests/unit/test_security_jwks.py`.
4. Actualizar `openmemory.md` con la referencia a este PBI cuando esté en progreso.

## Links
- Plan relacionado: `.github/plans/supabase-endpoints-plan.md`
- Plan general: `.github/plans/general-plan.instructions.md`
- Memoria relacionada: `openmemory.md` (buscar JWKS, Security)
