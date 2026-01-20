---
ID: PBI-0010
Title: Preparar para subir a producción
Status: Proposed
Priority: P0
Owner: TBD
Estimate: 2d
Created: 2026-01-18
Tags: infra, deploy, production
---

## Descripción
Validar y preparar artefactos y configuración para despliegue a producción: Dockerfiles, `docker-compose` (prod), variables de entorno, secrets en CI, y pasos de despliegue automatizado.

## Acceptance Criteria
- [ ] `Dockerfile` y pipeline CI/CD revisados y listos para producción
- [ ] `.env.example` documentado y secrets externalizados en CI
- [ ] Playbook de despliegue con comandos y rollback

## Additional Tasks (Railway + MCP)
- [ ] Crear un workflow de ejemplo de GitHub Actions que use `RAILWAY_API_KEY` desde Secrets y ejecute despliegue/migraciones con `railway` CLI (o MCP equivalente).
- [ ] Documentar cómo ejecutar migraciones en CI usando `railway run alembic upgrade head` o `railway run "uv run backend/main.py"` según el flujo elegido.
- [ ] Documentar fallback a Cloud SQL y comandos para usar `GCLOUD_SQL_USE_CONNECTOR=true` cuando aplique.

## Steps
1. Auditar `docker-compose.yml` y `Dockerfile` para producción.
2. Añadir `README` de despliegue y pasos de verificación.
3. Probar despliegue en staging.
