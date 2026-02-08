-- ============================================================================
-- Migration 09: Order (Ordenes) RPCs
-- Purpose: CRUD + status + payment RPCs for tenant ordenes/detalle_orden
-- Schema: schema-per-tenant (tenant_XXXXXX)
-- Security: SECURITY DEFINER + REVOKE PUBLIC + GRANT service_role
-- Depends on: 05_tenant_template.sql (ordenes, detalle_orden tables)
-- ============================================================================

-- ============================================================================
-- 1. get_tenant_orders
-- ============================================================================
CREATE OR REPLACE FUNCTION public.get_tenant_orders(
    p_tenant_id bigint,
    p_estado text DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_result jsonb;
    v_where text := '';
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    IF p_estado IS NOT NULL THEN
        v_where := format(' WHERE o.estado = %L', p_estado);
    END IF;

    EXECUTE format(
        'SELECT COALESCE(jsonb_agg(
            jsonb_build_object(
                ''id'', o.id,
                ''mesa_id'', o.mesa_id,
                ''mesa_nombre'', m.nombre,
                ''cliente_id'', o.cliente_id,
                ''estado'', o.estado,
                ''fecha_creacion'', o.fecha_creacion,
                ''total'', o.total,
                ''propina'', o.propina,
                ''tipo_pago'', o.tipo_pago,
                ''es_factura_electronica'', o.es_factura_electronica,
                ''items'', COALESCE((
                    SELECT jsonb_agg(
                        jsonb_build_object(
                            ''id'', d.id,
                            ''producto_id'', d.producto_id,
                            ''producto_nombre'', p.nombre,
                            ''cantidad'', d.cantidad,
                            ''precio_unitario'', d.precio_unitario,
                            ''subtotal'', d.subtotal,
                            ''nota'', d.nota
                        )
                    )
                    FROM %I.detalle_orden d
                    JOIN %I.productos p ON p.id = d.producto_id
                    WHERE d.orden_id = o.id
                ), ''[]''::jsonb)
            )
            ORDER BY o.fecha_creacion DESC
        ), ''[]''::jsonb)
        FROM %I.ordenes o
        JOIN %I.mesas m ON m.id = o.mesa_id' || v_where,
        v_schema, v_schema, v_schema, v_schema
    ) INTO v_result;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.get_tenant_orders(bigint, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_tenant_orders(bigint, text) TO service_role;

-- ============================================================================
-- 2. create_tenant_order (abrir orden)
-- ============================================================================
CREATE OR REPLACE FUNCTION public.create_tenant_order(
    p_tenant_id bigint,
    p_mesa_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_mesa_ocupada boolean;
    v_orden_id bigint;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    -- Check mesa
    EXECUTE format(
        'SELECT ocupada FROM %I.mesas WHERE id = $1',
        v_schema
    ) USING p_mesa_id INTO v_mesa_ocupada;

    IF v_mesa_ocupada IS NULL THEN
        RETURN jsonb_build_object('error', 'Mesa no encontrada');
    END IF;

    IF v_mesa_ocupada THEN
        RETURN jsonb_build_object('error', 'Mesa ocupada');
    END IF;

    -- Create order
    EXECUTE format(
        'INSERT INTO %I.ordenes (mesa_id, estado) VALUES ($1, ''abierta'') RETURNING id',
        v_schema
    ) USING p_mesa_id INTO v_orden_id;

    -- Mark mesa as occupied
    EXECUTE format(
        'UPDATE %I.mesas SET ocupada = true WHERE id = $1',
        v_schema
    ) USING p_mesa_id;

    RETURN jsonb_build_object('ok', true, 'orden_id', v_orden_id);
END;
$$;

REVOKE ALL ON FUNCTION public.create_tenant_order(bigint, bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.create_tenant_order(bigint, bigint) TO service_role;

-- ============================================================================
-- 3. update_tenant_order_status
-- ============================================================================
CREATE OR REPLACE FUNCTION public.update_tenant_order_status(
    p_tenant_id bigint,
    p_order_id bigint,
    p_estado text
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_updated boolean;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    EXECUTE format(
        'UPDATE %I.ordenes SET estado = $1 WHERE id = $2 AND estado != ''pagada''
         RETURNING true',
        v_schema
    ) USING p_estado, p_order_id INTO v_updated;

    IF v_updated IS NULL THEN
        RETURN jsonb_build_object('ok', false, 'error', 'Orden no encontrada o ya pagada');
    END IF;

    RETURN jsonb_build_object('ok', true);
END;
$$;

REVOKE ALL ON FUNCTION public.update_tenant_order_status(bigint, bigint, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.update_tenant_order_status(bigint, bigint, text) TO service_role;

-- ============================================================================
-- 4. add_item_to_tenant_order
-- ============================================================================
CREATE OR REPLACE FUNCTION public.add_item_to_tenant_order(
    p_tenant_id bigint,
    p_order_id bigint,
    p_producto_id bigint,
    p_cantidad integer DEFAULT 1,
    p_nota text DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_precio numeric;
    v_subtotal numeric;
    v_estado text;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    -- Get order estado
    EXECUTE format(
        'SELECT estado FROM %I.ordenes WHERE id = $1',
        v_schema
    ) USING p_order_id INTO v_estado;

    IF v_estado IS NULL THEN
        RETURN jsonb_build_object('error', 'Orden no encontrada');
    END IF;

    -- If entregada, reactivar
    IF v_estado = 'entregada' THEN
        EXECUTE format(
            'UPDATE %I.ordenes SET estado = ''abierta'' WHERE id = $1',
            v_schema
        ) USING p_order_id;
    END IF;

    -- Get product price
    EXECUTE format(
        'SELECT precio FROM %I.productos WHERE id = $1',
        v_schema
    ) USING p_producto_id INTO v_precio;

    IF v_precio IS NULL THEN
        RETURN jsonb_build_object('error', 'Producto no encontrado');
    END IF;

    v_subtotal := v_precio * p_cantidad;

    -- Insert detail
    EXECUTE format(
        'INSERT INTO %I.detalle_orden (orden_id, producto_id, cantidad, precio_unitario, subtotal, nota)
         VALUES ($1, $2, $3, $4, $5, $6)',
        v_schema
    ) USING p_order_id, p_producto_id, p_cantidad, v_precio, v_subtotal, p_nota;

    -- Update order total
    EXECUTE format(
        'UPDATE %I.ordenes SET total = total + $1 WHERE id = $2',
        v_schema
    ) USING v_subtotal, p_order_id;

    RETURN jsonb_build_object('ok', true);
END;
$$;

REVOKE ALL ON FUNCTION public.add_item_to_tenant_order(bigint, bigint, bigint, integer, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.add_item_to_tenant_order(bigint, bigint, bigint, integer, text) TO service_role;

-- ============================================================================
-- 5. pay_tenant_order
-- ============================================================================
CREATE OR REPLACE FUNCTION public.pay_tenant_order(
    p_tenant_id bigint,
    p_order_id bigint,
    p_propina numeric DEFAULT 0,
    p_metodo_pago text DEFAULT 'efectivo',
    p_factura_electronica boolean DEFAULT false,
    p_cliente_doc text DEFAULT NULL,
    p_cliente_nombre text DEFAULT NULL,
    p_cliente_email text DEFAULT NULL,
    p_cliente_tel text DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_schema text;
    v_estado text;
    v_mesa_id bigint;
    v_cliente_id bigint;
    v_item record;
    v_receta_items record;
BEGIN
    v_schema := 'tenant_' || lpad(p_tenant_id::text, 6, '0');

    -- Get order
    EXECUTE format(
        'SELECT estado, mesa_id FROM %I.ordenes WHERE id = $1',
        v_schema
    ) USING p_order_id INTO v_estado, v_mesa_id;

    IF v_estado IS NULL OR v_estado = 'pagada' THEN
        RETURN jsonb_build_object('error', 'Orden invalida o ya pagada');
    END IF;

    -- Handle client if provided
    IF p_cliente_doc IS NOT NULL THEN
        EXECUTE format(
            'SELECT id FROM %I.clientes WHERE nombre = $1',
            v_schema
        ) USING p_cliente_doc INTO v_cliente_id;

        IF v_cliente_id IS NULL THEN
            EXECUTE format(
                'INSERT INTO %I.clientes (nombre, email, telefono)
                 VALUES ($1, $2, $3) RETURNING id',
                v_schema
            ) USING COALESCE(p_cliente_nombre, 'Consumidor Final'),
                    p_cliente_email, p_cliente_tel
            INTO v_cliente_id;
        END IF;

        EXECUTE format(
            'UPDATE %I.ordenes SET cliente_id = $1 WHERE id = $2',
            v_schema
        ) USING v_cliente_id, p_order_id;
    END IF;

    -- Discount stock per recipe for each order item
    FOR v_item IN
        EXECUTE format(
            'SELECT d.producto_id, d.cantidad
             FROM %I.detalle_orden d WHERE d.orden_id = $1',
            v_schema
        ) USING p_order_id
    LOOP
        FOR v_receta_items IN
            EXECUTE format(
                'SELECT ri.insumo_id, ri.cantidad
                 FROM %I.recetas r
                 JOIN %I.receta_insumo ri ON ri.receta_id = r.id
                 WHERE r.producto_id = $1',
                v_schema, v_schema
            ) USING v_item.producto_id
        LOOP
            EXECUTE format(
                'UPDATE %I.insumos
                 SET stock_actual = GREATEST(0, stock_actual - $1)
                 WHERE id = $2',
                v_schema
            ) USING v_receta_items.cantidad * v_item.cantidad, v_receta_items.insumo_id;
        END LOOP;
    END LOOP;

    -- Close order
    EXECUTE format(
        'UPDATE %I.ordenes
         SET propina = $1, tipo_pago = $2, es_factura_electronica = $3, estado = ''pagada''
         WHERE id = $4',
        v_schema
    ) USING p_propina, p_metodo_pago, p_factura_electronica, p_order_id;

    -- Free mesa
    EXECUTE format(
        'UPDATE %I.mesas SET ocupada = false WHERE id = $1',
        v_schema
    ) USING v_mesa_id;

    RETURN jsonb_build_object('ok', true);
END;
$$;

REVOKE ALL ON FUNCTION public.pay_tenant_order(bigint, bigint, numeric, text, boolean, text, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.pay_tenant_order(bigint, bigint, numeric, text, boolean, text, text, text, text) TO service_role;
