# Nota: Conexión DB local de pruebas

Fecha: 2026-01-18

- Estado: Conexión al entorno de pruebas local (`app_db`) establecida correctamente desde VS Code usando la extensión `ms-ossdata.vscode-pgsql`.
- Causa del fallo inicial: puerto host previamente ocupado por otra instancia local de Postgres. Esto impedía que el contenedor recibiera conexiones en el puerto esperado.
- Acción/solución aplicada: se cambió el mapeo de puertos en `docker-compose.yml` para exponer el puerto host `7431` y mapearlo al puerto del contenedor `5432` (`7431:5432`). Además se fijó la imagen de Postgres a `postgres:15` para compatibilidad con los scripts de inicialización.
- Resultado: el equipo puede conectarse a la base `app_db` desde VS Code y desde la terminal (`psql`) usando host `localhost`, puerto `7431`, usuario `postgres`. No se almacena ni registra ninguna contraseña en esta memoria.
- Uso del asistente: este agente puede interactuar con la DB de pruebas (leer esquemas/tablas y ejecutar consultas de inspección) cuando la conexión está activa en VS Code. Esto permite usar el bot como herramienta de consulta y diagnóstico sobre la DB local de pruebas.
- Nota de seguridad: No almacenar secretos en la memoria; documentar variables necesarias en `.env.example` (valores dummy) y usar secrets managers en CI/CD.
