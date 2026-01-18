-- crear usuario necesario
CREATE USER app_user WITH PASSWORD 'dev_password';
-- Dar permisos para crear schemas
ALTER USER app_user CREATEDB;
