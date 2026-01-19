---
name: project-docs
description: Guidelines for updating documentation (`docs/`, `openmemory.md`, `.github/plans`).
---

# Project Docs Skill

When to use:
- When changes affect developer workflow, tests, or architectural decisions.

Procedure:
1. Add concise, actionable notes to `docs/tests.md` and `openmemory.md` for changes that affect running or testing the project.
2. When closing PBIs, update the corresponding markdown under `.github/plans/tasks/` and reference the commit/PR.
3. Keep examples and commands copyable; use PowerShell blocks for Windows-specific steps.
4. Keep `.env.example` in sync when adding required environment variables.

Examples:
- Document test fixes and environment variables required for integration tests.

Resources:
- Markdown style: prefer short sections, code blocks, and links to files.
