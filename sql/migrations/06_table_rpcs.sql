-- ============================================================================
-- Migration 06: Table (Mesas) RPCs
-- Purpose: CRUD RPCs for tenant mesas table
-- Schema: schema-per-tenant (tenant_XXXXXX)
-- Security: SECURITY DEFINER + REVOKE PUBLIC + GRANT service_role
-- Depends on: 05_tenant_template.sql (mesas, ordenes tables)
-- Edge Function: table_management (list, create, update, update_status)
-- ============================================================================

-- ============================================================================
-- 1. get_tenant_tables
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_tables(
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
                ''id'', m.id,
                ''nombre'', m.nombre,
                ''ocupada'', m.ocupada,
                ''notas'', m.notas,
                ''estado_visual'', CASE
                    WHEN m.ocupada THEN COALESCE(
                        (SELECT o.estado FROM %I.ordenes o
                         WHERE o.mesa_id = m.id AND o.estado != ''pagada''
                         ORDER BY o.fecha_creacion DESC LIMIT 1),
                        ''ocupada''
                    )
                    ELSE ''libre''
                END
            )
        ), ''[]''::jsonb)
        FROM %I.mesas m',
        v_schema, v_schema
    ) INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_tables(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_tables(bigint) TO service_role;

-- ============================================================================
-- 2. create_tenant_table
-- ============================================================================
CREATE OR REPLACE FUNCTION public.create_tenant_table(
    p_tenant_id bigint,
    p_nombre text,
    p_notas text DEFAULT NULL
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
        'INSERT INTO %I.mesas (nombre, notas)
         VALUES ($1, $2)
         RETURNING jsonb_build_object(
             ''id'', id,
             ''nombre'', nombre,
             ''ocupada'', ocupada,
             ''notas'', notas
         )',
        v_schema
    ) USING p_nombre, p_notas
    INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.create_tenant_table(bigint, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.create_tenant_table(bigint, text, text) TO service_role;

-- ============================================================================
-- 3. update_tenant_table
-- ============================================================================
CREATE OR REPLACE FUNCTION public.update_tenant_table(
    p_tenant_id bigint,
    p_table_id bigint,
    p_nombre text DEFAULT NULL,
    p_notas text DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_result jsonb;
    v_sets text[] := '{}';
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    IF p_nombre IS NOT NULL THEN
        v_sets := array_append(v_sets, format('nombre = %L', p_nombre));
    END IF;
    IF p_notas IS NOT NULL THEN
        v_sets := array_append(v_sets, format('notas = %L', p_notas));
    END IF;

    IF array_length(v_sets, 1) IS NULL THEN
        RETURN jsonb_build_object('error', 'No fields to update');
    END IF;

    EXECUTE format(
        'UPDATE %I.mesas SET %s WHERE id = $1
         RETURNING jsonb_build_object(
             ''id'', id,
             ''nombre'', nombre,
             ''ocupada'', ocupada,
             ''notas'', notas
         )',
        v_schema,
        array_to_string(v_sets, ', ')
    ) USING p_table_id
    INTO v_result;

    IF v_result IS NULL THEN
        RETURN jsonb_build_object('error', 'Mesa no encontrada');
    END IF;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.update_tenant_table(bigint, bigint, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.update_tenant_table(bigint, bigint, text, text) TO service_role;

-- ============================================================================
-- 4. update_tenant_table_status
-- ============================================================================
CREATE OR REPLACE FUNCTION public.update_tenant_table_status(
    p_tenant_id bigint,
    p_table_id bigint,
    p_ocupada boolean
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
        'UPDATE %I.mesas SET ocupada = $1 WHERE id = $2
         RETURNING jsonb_build_object(
             ''id'', id,
             ''nombre'', nombre,
             ''ocupada'', ocupada,
             ''notas'', notas
         )',
        v_schema
    ) USING p_ocupada, p_table_id
    INTO v_result;

    IF v_result IS NULL THEN
        RETURN jsonb_build_object('error', 'Mesa no encontrada');
    END IF;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.update_tenant_table_status(bigint, bigint, boolean) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.update_tenant_table_status(bigint, bigint, boolean) TO service_role;
