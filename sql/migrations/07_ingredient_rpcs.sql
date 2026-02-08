-- ============================================================================
-- Migration 07: Ingredient (Insumos) RPCs
-- Purpose: CRUD + stock adjustment RPCs for tenant insumos table
-- Schema: schema-per-tenant (tenant_XXXXXX)
-- Security: SECURITY DEFINER + REVOKE PUBLIC + GRANT service_role
-- Depends on: 05_tenant_template.sql (insumos table)
-- Edge Function: ingredient_management (list, create, update, delete, adjust_stock)
-- ============================================================================

-- ============================================================================
-- 1. get_tenant_ingredients
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_ingredients(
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
                ''id'', i.id,
                ''nombre'', i.nombre,
                ''unidad_medida'', i.unidad_medida,
                ''costo'', i.costo,
                ''stock_actual'', i.stock_actual,
                ''nota'', i.nota
            )
        ), ''[]''::jsonb)
        FROM %I.insumos i',
        v_schema
    ) INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_ingredients(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_ingredients(bigint) TO service_role;

-- ============================================================================
-- 2. create_tenant_ingredient
-- ============================================================================
CREATE OR REPLACE FUNCTION public.create_tenant_ingredient(
    p_tenant_id bigint,
    p_nombre text,
    p_unidad_medida text,
    p_costo numeric DEFAULT 0,
    p_stock_actual numeric DEFAULT 0,
    p_nota text DEFAULT NULL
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

    -- Check uniqueness
    EXECUTE format(
        'SELECT EXISTS(SELECT 1 FROM %I.insumos WHERE nombre = $1)',
        v_schema
    ) USING p_nombre INTO v_exists;

    IF v_exists THEN
        RETURN jsonb_build_object('error', 'Insumo ya existe con ese nombre');
    END IF;

    EXECUTE format(
        'INSERT INTO %I.insumos (nombre, unidad_medida, costo, stock_actual, nota)
         VALUES ($1, $2, $3, $4, $5)
         RETURNING jsonb_build_object(
             ''id'', id,
             ''nombre'', nombre,
             ''unidad_medida'', unidad_medida,
             ''costo'', costo,
             ''stock_actual'', stock_actual,
             ''nota'', nota
         )',
        v_schema
    ) USING p_nombre, p_unidad_medida, p_costo, p_stock_actual, p_nota
    INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.create_tenant_ingredient(bigint, text, text, numeric, numeric, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.create_tenant_ingredient(bigint, text, text, numeric, numeric, text) TO service_role;

-- ============================================================================
-- 3. update_tenant_ingredient
-- ============================================================================
CREATE OR REPLACE FUNCTION public.update_tenant_ingredient(
    p_tenant_id bigint,
    p_ingredient_id bigint,
    p_nombre text DEFAULT NULL,
    p_unidad_medida text DEFAULT NULL,
    p_costo numeric DEFAULT NULL,
    p_stock_actual numeric DEFAULT NULL,
    p_nota text DEFAULT NULL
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
    IF p_unidad_medida IS NOT NULL THEN
        v_sets := array_append(v_sets, format('unidad_medida = %L', p_unidad_medida));
    END IF;
    IF p_costo IS NOT NULL THEN
        v_sets := array_append(v_sets, format('costo = %s', p_costo));
    END IF;
    IF p_stock_actual IS NOT NULL THEN
        v_sets := array_append(v_sets, format('stock_actual = %s', p_stock_actual));
    END IF;
    IF p_nota IS NOT NULL THEN
        v_sets := array_append(v_sets, format('nota = %L', p_nota));
    END IF;

    IF array_length(v_sets, 1) IS NULL THEN
        RETURN jsonb_build_object('error', 'No fields to update');
    END IF;

    EXECUTE format(
        'UPDATE %I.insumos SET %s WHERE id = $1
         RETURNING jsonb_build_object(
             ''id'', id,
             ''nombre'', nombre,
             ''unidad_medida'', unidad_medida,
             ''costo'', costo,
             ''stock_actual'', stock_actual,
             ''nota'', nota
         )',
        v_schema,
        array_to_string(v_sets, ', ')
    ) USING p_ingredient_id
    INTO v_result;

    IF v_result IS NULL THEN
        RETURN jsonb_build_object('error', 'Insumo no encontrado');
    END IF;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.update_tenant_ingredient(bigint, bigint, text, text, numeric, numeric, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.update_tenant_ingredient(bigint, bigint, text, text, numeric, numeric, text) TO service_role;

-- ============================================================================
-- 4. delete_tenant_ingredient
-- ============================================================================
CREATE OR REPLACE FUNCTION public.delete_tenant_ingredient(
    p_tenant_id bigint,
    p_ingredient_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_deleted boolean;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    EXECUTE format(
        'DELETE FROM %I.insumos WHERE id = $1 RETURNING true',
        v_schema
    ) USING p_ingredient_id INTO v_deleted;

    IF v_deleted IS NULL THEN
        RETURN jsonb_build_object('success', false, 'error', 'Insumo no encontrado');
    END IF;

    RETURN jsonb_build_object('success', true);
END;
$$;

REVOKE ALL ON FUNCTION public.delete_tenant_ingredient(bigint, bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.delete_tenant_ingredient(bigint, bigint) TO service_role;

-- ============================================================================
-- 5. adjust_tenant_ingredient_stock
-- ============================================================================
CREATE OR REPLACE FUNCTION public.adjust_tenant_ingredient_stock(
    p_tenant_id bigint,
    p_ingredient_id bigint,
    p_quantity numeric,
    p_operation text DEFAULT 'add'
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

    IF p_operation = 'add' THEN
        EXECUTE format(
            'UPDATE %I.insumos SET stock_actual = stock_actual + $1 WHERE id = $2
             RETURNING jsonb_build_object(
                 ''id'', id, ''nombre'', nombre, ''stock_actual'', stock_actual
             )',
            v_schema
        ) USING p_quantity, p_ingredient_id INTO v_result;
    ELSIF p_operation = 'subtract' THEN
        EXECUTE format(
            'UPDATE %I.insumos SET stock_actual = GREATEST(0, stock_actual - $1) WHERE id = $2
             RETURNING jsonb_build_object(
                 ''id'', id, ''nombre'', nombre, ''stock_actual'', stock_actual
             )',
            v_schema
        ) USING p_quantity, p_ingredient_id INTO v_result;
    ELSIF p_operation = 'set' THEN
        EXECUTE format(
            'UPDATE %I.insumos SET stock_actual = $1 WHERE id = $2
             RETURNING jsonb_build_object(
                 ''id'', id, ''nombre'', nombre, ''stock_actual'', stock_actual
             )',
            v_schema
        ) USING p_quantity, p_ingredient_id INTO v_result;
    ELSE
        RETURN jsonb_build_object('error', 'Invalid operation. Use: add, subtract, set');
    END IF;

    IF v_result IS NULL THEN
        RETURN jsonb_build_object('error', 'Insumo no encontrado');
    END IF;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.adjust_tenant_ingredient_stock(bigint, bigint, numeric, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.adjust_tenant_ingredient_stock(bigint, bigint, numeric, text) TO service_role;
