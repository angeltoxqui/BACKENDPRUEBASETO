---
name: backend-tests
description: Practices for unit and integration tests in `backend/tests` including fixtures and integration requirements.
---

# Backend Tests Skill

When to use:
- Writing or updating tests in `backend/tests`, or modifying test fixtures.

Procedure:
1. Determine if test is unit or integration (`@pytest.mark.integration`).
2. For integration tests, ensure `DOCKER_TEST_MASTER_DATABASE_URL` or `MASTER_DATABASE_URL` is set and documented in `.env.docker`.
3. Use fixtures in `backend/tests/conftest.py` and avoid importing modules that instantiate `Settings` at import time.
4. Run the affected tests locally before pushing; prefer running with `-q` for quicker feedback.
5. Document test-specific environment needs in `docs/tests.md` and record notable fixes in `openmemory.md`.

Examples:
- Use `TestingSessionLocal` to run direct SQL for integration validation, as in `test_tenancy.py`.

Resources:
- Pytest docs: https://docs.pytest.org/
