---
name: backend-core
description: Procedimientos para trabajar con `backend/app/core` (config, security, middleware). Usar cuando se modifiquen settings, seguridad o middleware.
---

# Backend Core Skill

When to use:
- Changes to `backend/app/core/config.py`, `backend/app/core/security*`, or `backend/app/core/middleware/*`.

Procedure:
1. Read `get_settings()` and current environment handling before editing.
2. Prefer lazy loading of `Settings` (use `get_settings()` at call sites, not at module import).
3. If adding security logic (JWKS/JWT), fetch upstream docs with `mcp_context7_get-library-docs` and validate against Supabase recommendations.
4. Run unit tests focusing on security and config modules; add tests for any behavioral change.
5. Document required env vars in `.env.example` and add entry to `openmemory.md` if it affects runtime behavior.

Examples:
- Add dependency `get_current_user()` returning claims using `JWKSManager`.

Resources:
- Pydantic Settings v2: https://docs.pydantic.dev/latest/concepts/pydantic_settings/
- FastAPI dependencies: https://fastapi.tiangolo.com/tutorial/dependencies/
