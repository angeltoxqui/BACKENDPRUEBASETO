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

## Steps
1. Auditar `docker-compose.yml` y `Dockerfile` para producción.
2. Añadir `README` de despliegue y pasos de verificación.
3. Probar despliegue en staging.
