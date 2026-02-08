-- ============================================================================
-- Migration 10: Report RPCs
-- Purpose: Report RPCs for tenant analytics (today, dashboard, stock, movements)
-- Schema: schema-per-tenant (tenant_XXXXXX)
-- Security: SECURITY DEFINER + REVOKE PUBLIC + GRANT service_role
-- Depends on: 05_tenant_template.sql (ordenes, productos, insumos tables)
-- ============================================================================

-- ============================================================================
-- 1. get_tenant_report_today
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_report_today(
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
        'SELECT jsonb_build_object(
            ''total_dinero_ventas'', COALESCE(SUM(total), 0),
            ''total_propinas'', COALESCE(SUM(propina), 0),
            ''total_caja'', COALESCE(SUM(total + propina), 0),
            ''cantidad_mesas_atendidas'', COUNT(*)
        )
        FROM %I.ordenes
        WHERE estado = ''pagada'' AND fecha_creacion::date = CURRENT_DATE',
        v_schema
    ) INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_report_today(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_report_today(bigint) TO service_role;

-- ============================================================================
-- 2. get_tenant_dashboard
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_dashboard(
    p_tenant_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_ranking jsonb;
    v_finanzas jsonb;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    -- Product ranking
    EXECUTE format(
        'SELECT COALESCE(jsonb_build_object(
            ''labels'', COALESCE(jsonb_agg(nombre), ''[]''::jsonb),
            ''data'', COALESCE(jsonb_agg(total_vendido), ''[]''::jsonb)
        ), ''{"labels":[],"data":[]}''::jsonb)
        FROM (
            SELECT p.nombre, SUM(d.cantidad) as total_vendido
            FROM %I.detalle_orden d
            JOIN %I.productos p ON p.id = d.producto_id
            GROUP BY p.id, p.nombre
            ORDER BY total_vendido DESC
        ) sub',
        v_schema, v_schema
    ) INTO v_ranking;

    -- Today financials
    EXECUTE format(
        'SELECT jsonb_build_object(
            ''neto'', COALESCE(SUM(total), 0),
            ''propinas'', COALESCE(SUM(propina), 0)
        )
        FROM %I.ordenes
        WHERE estado = ''pagada'' AND fecha_creacion::date = CURRENT_DATE',
        v_schema
    ) INTO v_finanzas;

    RETURN jsonb_build_object(
        'ranking', v_ranking,
        'finanzas', v_finanzas
    );
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_dashboard(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_dashboard(bigint) TO service_role;

-- ============================================================================
-- 3. get_tenant_stock_report
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_stock_report(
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
                ''nombre'', i.nombre,
                ''stock'', i.stock_actual,
                ''unidad'', i.unidad_medida,
                ''costo'', i.costo
            )
        ), ''[]''::jsonb)
        FROM %I.insumos i',
        v_schema
    ) INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_stock_report(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_stock_report(bigint) TO service_role;

-- ============================================================================
-- 4. get_tenant_movements
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_movements(
    p_tenant_id bigint,
    p_limit integer DEFAULT 50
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
                ''fecha'', to_char(o.fecha_creacion, ''YYYY-MM-DD HH24:MI''),
                ''producto'', p.nombre,
                ''cantidad'', d.cantidad,
                ''tipo'', ''Venta''
            )
        ), ''[]''::jsonb)
        FROM (
            SELECT d.cantidad, d.producto_id, d.orden_id
            FROM %I.detalle_orden d
            JOIN %I.ordenes o ON o.id = d.orden_id
            ORDER BY o.fecha_creacion DESC
            LIMIT $1
        ) d
        JOIN %I.ordenes o ON o.id = d.orden_id
        JOIN %I.productos p ON p.id = d.producto_id',
        v_schema, v_schema, v_schema, v_schema
    ) USING p_limit INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_movements(bigint, integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_movements(bigint, integer) TO service_role;

-- ============================================================================
-- 5. get_tenant_kitchen_orders (pending orders for kitchen)
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_kitchen_orders(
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
                ''orden_id'', o.id,
                ''mesa'', m.nombre,
                ''minutos_espera'', EXTRACT(EPOCH FROM (now() - o.fecha_creacion))::int / 60,
                ''estado'', o.estado,
                ''items'', COALESCE((
                    SELECT jsonb_agg(
                        jsonb_build_object(
                            ''producto'', p.nombre,
                            ''cantidad'', d.cantidad,
                            ''nota'', d.nota
                        )
                    )
                    FROM %I.detalle_orden d
                    JOIN %I.productos p ON p.id = d.producto_id
                    WHERE d.orden_id = o.id
                ), ''[]''::jsonb)
            )
            ORDER BY o.fecha_creacion ASC
        ), ''[]''::jsonb)
        FROM %I.ordenes o
        JOIN %I.mesas m ON m.id = o.mesa_id
        WHERE o.estado IN (''abierta'', ''listo_para_entregar'')',
        v_schema, v_schema, v_schema, v_schema
    ) INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_kitchen_orders(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_kitchen_orders(bigint) TO service_role;
