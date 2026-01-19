-- Eliminar schema tenant específico (irreversible).
-- Reemplaza tenant_000001 por el schema objetivo.
-- Ejecutar con cuidado y tras backup.

-- Ejemplo: eliminar tenant_000001
DROP SCHEMA IF EXISTS tenant_000001 CASCADE;
