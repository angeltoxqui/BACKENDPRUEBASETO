# Agent Skills (Copilot)

Este directorio contiene **Agent Skills** para GitHub Copilot (coding agent / Copilot CLI / VS Code Agent Mode).

Según la documentación oficial, **cada skill vive en su propia carpeta** y debe incluir un archivo obligatorio `SKILL.md` con frontmatter YAML (`name`, `description`).

## Cómo usar

- Cuando le pidas algo al agente, describe la tarea y, si aplica, menciona la skill por su `name`.
  - Ejemplo: "Usa la skill `repo-dev-and-tests` y dime cómo correr tests en Windows".

## Skills incluidas

- `repo-dev-and-tests`: cómo levantar el backend y correr tests.
- `add-fastapi-router`: patrón para agregar endpoints/routers sin romper `/api/v1`.
- `database-multi-tenant`: cómo funciona master DB vs tenant DB hoy, y cómo evolucionar a schema-per-tenant.
- `superadmin-tenant-provisioning`: CRUD de tenants y cómo extender provisioning.
- `auth-and-security-hardening`: checklist de hardening de auth (hashing, JWT, Supabase JWKS plan).
