---
name: auth-and-security-hardening
description: Checklist para endurecer autenticación y seguridad del backend (hashing, JWT, roles) y alinearlo con Supabase/JWKS en el roadmap.
---

## Objetivo

Evitar auth insegura (passwords en claro, JWT mal validados) y preparar migración a Supabase Auth/JWKS.

## Estado actual (hoy)

- Superadmin: JWT propio (PyJWT) y `SECRET_KEY`/`ALGORITHM`.
- Usuarios “normales”: el login actual consulta `Usuario.password == request.password` (en claro) en `backend/app/routers/public/auth.py`.
- `backend/app/core/security.py` está vacío (pendiente para centralizar dependencias de seguridad).

## Checklist mínimo (MVP seguro)

1) **Hash de contraseñas**
- Usar `passlib[bcrypt]` (ya está en deps)
- Nunca comparar password en claro en query SQL

2) **JWT**
- Centralizar creación/validación en `backend/app/core/security.py`
- Expiración clara (`exp`), algoritmos permitidos, errores 401/403 consistentes

3) **Roles y autorización**
- Definir roles (admin/cajero/cocinero/mesero) en modelo y validar por endpoint

4) **Plan Supabase (roadmap)**
- Owners/superadmin: validar JWT de Supabase por JWKS (`/auth/v1/.well-known/jwks.json`)
- Employees: login por QR y JWT propio (según plan)

## Tests recomendados

- Login falla con credenciales inválidas
- Login ok retorna token
- Token expirado => 401
- Usuario sin rol => 403

## Notas

- No pegar tokens en logs.
- No almacenar secretos en el repo.
