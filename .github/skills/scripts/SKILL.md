---
name: dev-scripts
description: Conventions for creating and updating helper scripts under `scripts/` and `backend/scripts`.
---

# Dev Scripts Skill

When to use:
- Adding or changing utility scripts used for local development, diagnostics or CI helper tasks.

Procedure:
1. Ensure scripts are idempotent and provide `--help`.
2. Avoid printing secrets; accept env vars and document required inputs.
3. Add examples of usage in the script header and in `docs/` if the script is part of developer workflow.
4. If script touches infrastructure (DB, Docker), include a dry-run or confirmation flag.

Examples:
- `scripts/supabase_probe.py` should summarize JWKS and API connectivity without printing keys.

Resources:
- Best practices for CLI scripts: document flags and examples.
