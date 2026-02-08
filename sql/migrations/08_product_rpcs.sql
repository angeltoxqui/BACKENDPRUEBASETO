-- ============================================================================
-- Migration 08: Product (Productos) RPCs
-- Purpose: CRUD RPCs for tenant productos/recetas/receta_insumo tables
-- Schema: schema-per-tenant (tenant_XXXXXX)
-- Security: SECURITY DEFINER + REVOKE PUBLIC + GRANT service_role
-- Depends on: 05_tenant_template.sql (productos, recetas, receta_insumo, insumos)
-- Edge Function: product_management (list, create, update, delete)
-- ============================================================================

-- ============================================================================
-- 1. get_tenant_products
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_products(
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
                ''id'', p.id,
                ''nombre'', p.nombre,
                ''precio'', p.precio,
                ''nota'', p.nota,
                ''ingredientes'', COALESCE((
                    SELECT jsonb_agg(
                        jsonb_build_object(
                            ''insumo_id'', ri.insumo_id,
                            ''nombre_insumo'', i.nombre,
                            ''cantidad_requerida'', ri.cantidad
                        )
                    )
                    FROM %I.recetas r
                    JOIN %I.receta_insumo ri ON ri.receta_id = r.id
                    JOIN %I.insumos i ON i.id = ri.insumo_id
                    WHERE r.producto_id = p.id
                ), ''[]''::jsonb)
            )
        ), ''[]''::jsonb)
        FROM %I.productos p',
        v_schema, v_schema, v_schema, v_schema
    ) INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_products(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_products(bigint) TO service_role;

-- ============================================================================
-- 2. create_tenant_product
-- ============================================================================
CREATE OR REPLACE FUNCTION public.create_tenant_product(
    p_tenant_id bigint,
    p_nombre text,
    p_precio numeric,
    p_nota text DEFAULT NULL,
    p_ingredientes jsonb DEFAULT '[]'::jsonb
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_product_id bigint;
    v_receta_id bigint;
    v_ing record;
    v_nombres text[] := '{}';
    v_insumo_nombre text;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    -- Insert product
    EXECUTE format(
        'INSERT INTO %I.productos (nombre, precio, nota) VALUES ($1, $2, $3) RETURNING id',
        v_schema
    ) USING p_nombre, p_precio, p_nota INTO v_product_id;

    -- Create recipe
    EXECUTE format(
        'INSERT INTO %I.recetas (producto_id) VALUES ($1) RETURNING id',
        v_schema
    ) USING v_product_id INTO v_receta_id;

    -- Add recipe ingredients
    FOR v_ing IN SELECT * FROM jsonb_to_recordset(p_ingredientes)
        AS x(insumo_id bigint, cantidad_requerida numeric)
    LOOP
        EXECUTE format(
            'INSERT INTO %I.receta_insumo (receta_id, insumo_id, cantidad)
             VALUES ($1, $2, $3)',
            v_schema
        ) USING v_receta_id, v_ing.insumo_id, v_ing.cantidad_requerida;

        -- Collect ingredient name for auto-nota
        EXECUTE format(
            'SELECT nombre FROM %I.insumos WHERE id = $1',
            v_schema
        ) USING v_ing.insumo_id INTO v_insumo_nombre;

        IF v_insumo_nombre IS NOT NULL THEN
            v_nombres := array_append(v_nombres, v_insumo_nombre);
        END IF;
    END LOOP;

    -- Auto-fill nota if empty
    IF p_nota IS NULL AND array_length(v_nombres, 1) > 0 THEN
        EXECUTE format(
            'UPDATE %I.productos SET nota = $1 WHERE id = $2',
            v_schema
        ) USING array_to_string(v_nombres, ', '), v_product_id;
    ELSIF p_nota IS NULL THEN
        EXECUTE format(
            'UPDATE %I.productos SET nota = ''Sin ingredientes base'' WHERE id = $1',
            v_schema
        ) USING v_product_id;
    END IF;

    RETURN jsonb_build_object(
        'id', v_product_id,
        'nombre', p_nombre,
        'precio', p_precio,
        'nota', COALESCE(p_nota, array_to_string(v_nombres, ', '), 'Sin ingredientes base')
    );
END;
$$;

REVOKE ALL ON FUNCTION public.create_tenant_product(bigint, text, numeric, text, jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.create_tenant_product(bigint, text, numeric, text, jsonb) TO service_role;

-- ============================================================================
-- 3. update_tenant_product
-- ============================================================================
CREATE OR REPLACE FUNCTION public.update_tenant_product(
    p_tenant_id bigint,
    p_product_id bigint,
    p_nombre text DEFAULT NULL,
    p_precio numeric DEFAULT NULL,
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
    IF p_precio IS NOT NULL THEN
        v_sets := array_append(v_sets, format('precio = %s', p_precio));
    END IF;
    IF p_nota IS NOT NULL THEN
        v_sets := array_append(v_sets, format('nota = %L', p_nota));
    END IF;

    IF array_length(v_sets, 1) IS NULL THEN
        RETURN jsonb_build_object('error', 'No fields to update');
    END IF;

    EXECUTE format(
        'UPDATE %I.productos SET %s WHERE id = $1
         RETURNING jsonb_build_object(
             ''id'', id, ''nombre'', nombre, ''precio'', precio, ''nota'', nota
         )',
        v_schema,
        array_to_string(v_sets, ', ')
    ) USING p_product_id INTO v_result;

    IF v_result IS NULL THEN
        RETURN jsonb_build_object('error', 'Producto no encontrado');
    END IF;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.update_tenant_product(bigint, bigint, text, numeric, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.update_tenant_product(bigint, bigint, text, numeric, text) TO service_role;

-- ============================================================================
-- 4. delete_tenant_product
-- ============================================================================
CREATE OR REPLACE FUNCTION public.delete_tenant_product(
    p_tenant_id bigint,
    p_product_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_deleted boolean;
    v_receta_ids bigint[];
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    -- Get recipe IDs
    EXECUTE format(
        'SELECT COALESCE(array_agg(id), ARRAY[]::bigint[])
         FROM %I.recetas WHERE producto_id = $1',
        v_schema
    ) USING p_product_id INTO v_receta_ids;

    -- Delete recipe ingredients
    IF array_length(v_receta_ids, 1) > 0 THEN
        EXECUTE format(
            'DELETE FROM %I.receta_insumo WHERE receta_id = ANY($1)',
            v_schema
        ) USING v_receta_ids;
    END IF;

    -- Delete recipes
    EXECUTE format(
        'DELETE FROM %I.recetas WHERE producto_id = $1',
        v_schema
    ) USING p_product_id;

    -- Delete product
    EXECUTE format(
        'DELETE FROM %I.productos WHERE id = $1 RETURNING true',
        v_schema
    ) USING p_product_id INTO v_deleted;

    IF v_deleted IS NULL THEN
        RETURN jsonb_build_object('success', false, 'error', 'Producto no encontrado');
    END IF;

    RETURN jsonb_build_object('success', true);
END;
$$;

REVOKE ALL ON FUNCTION public.delete_tenant_product(bigint, bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.delete_tenant_product(bigint, bigint) TO service_role;
