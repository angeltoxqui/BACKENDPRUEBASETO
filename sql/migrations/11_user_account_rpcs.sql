-- ============================================================================
-- Migration 11: User Account RPCs
-- Purpose: CRUD RPCs for tenant user_account table (empleados internos)
-- Schema: schema-per-tenant (tenant_XXXXXX)
-- Security: SECURITY DEFINER + REVOKE PUBLIC + GRANT service_role
-- Depends on: 05_tenant_template.sql (user_account table)
-- ============================================================================

-- ============================================================================
-- 1. get_tenant_user_accounts
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_user_accounts(
    p_tenant_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_result jsonb;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    EXECUTE format(
        'SELECT COALESCE(jsonb_agg(
            jsonb_build_object(
                ''id'', u.id,
                ''username'', u.username,
                ''rol'', u.rol,
                ''fecha_creacion'', u.fecha_creacion
            )
        ), ''[]''::jsonb)
        FROM %I.user_account u',
        v_schema
    ) INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_user_accounts(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_user_accounts(bigint) TO service_role;

-- ============================================================================
-- 2. create_tenant_user_account
-- ============================================================================
CREATE OR REPLACE FUNCTION public.create_tenant_user_account(
    p_tenant_id bigint,
    p_username text,
    p_password text,
    p_rol text
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_result jsonb;
    v_exists boolean;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    -- Check unique username
    EXECUTE format(
        'SELECT EXISTS(SELECT 1 FROM %I.user_account WHERE username = $1)',
        v_schema
    ) USING p_username INTO v_exists;

    IF v_exists THEN
        RETURN jsonb_build_object('error', 'Usuario en uso');
    END IF;

    EXECUTE format(
        'INSERT INTO %I.user_account (username, password, rol)
         VALUES ($1, $2, $3)
         RETURNING jsonb_build_object(
             ''id'', id,
             ''username'', username,
             ''rol'', rol,
             ''fecha_creacion'', fecha_creacion
         )',
        v_schema
    ) USING p_username, p_password, p_rol
    INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.create_tenant_user_account(bigint, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.create_tenant_user_account(bigint, text, text, text) TO service_role;

-- ============================================================================
-- 3. delete_tenant_user_account
-- ============================================================================
CREATE OR REPLACE FUNCTION public.delete_tenant_user_account(
    p_tenant_id bigint,
    p_user_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_username text;
    v_deleted boolean;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    -- Check if user is admin (protected)
    EXECUTE format(
        'SELECT username FROM %I.user_account WHERE id = $1',
        v_schema
    ) USING p_user_id INTO v_username;

    IF v_username IS NULL THEN
        RETURN jsonb_build_object('ok', false, 'error', 'Usuario no encontrado');
    END IF;

    IF v_username = 'admin' THEN
        RETURN jsonb_build_object('ok', false, 'error', 'No se puede eliminar el usuario admin');
    END IF;

    EXECUTE format(
        'DELETE FROM %I.user_account WHERE id = $1 RETURNING true',
        v_schema
    ) USING p_user_id INTO v_deleted;

    RETURN jsonb_build_object('ok', true);
END;
$$;

REVOKE ALL ON FUNCTION public.delete_tenant_user_account(bigint, bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.delete_tenant_user_account(bigint, bigint) TO service_role;
