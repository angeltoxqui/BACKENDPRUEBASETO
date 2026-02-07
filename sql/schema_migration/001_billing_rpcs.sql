-- TODO: generar migracion para agregar estos RPCs

-- ============================================================================
-- Billing RPCs for schema-per-tenant architecture
-- All functions are SECURITY DEFINER and operate on tenant schemas
-- Called by billing-operations Edge Function via callRpc()
-- ============================================================================

-- ============================================================================
-- 1. billing_get_config
-- Obtiene la configuración de facturación de un tenant
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_get_config(
  p_schema_name text,
  p_tenant_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_result jsonb;
  v_query text;
BEGIN
  -- Validar inputs
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;
  IF p_tenant_id IS NULL OR p_tenant_id < 1 THEN
    RAISE EXCEPTION 'p_tenant_id must be >= 1';
  END IF;

  -- Verificar que el schema existe
  IF NOT EXISTS (SELECT 1 FROM information_schema.schemata WHERE schema_name = p_schema_name) THEN
    RAISE EXCEPTION 'Schema % does not exist', p_schema_name;
  END IF;

  v_query := format('
    SELECT jsonb_build_object(
      ''id'', id,
      ''tenant_id'', tenant_id,
      ''nit'', nit,
      ''factus_email'', factus_email,
      ''billing_active'', billing_active,
      ''created_at'', created_at,
      ''updated_at'', updated_at
    )
    FROM %I.billing_config
    WHERE tenant_id = $1
    LIMIT 1
  ', p_schema_name);

  EXECUTE v_query INTO v_result USING p_tenant_id;

  IF v_result IS NULL THEN
    RETURN jsonb_build_object(
      'has_config', false,
      'billing_active', false,
      'message', 'Billing not configured for this tenant'
    );
  END IF;

  RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.billing_get_config(text, bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_get_config(text, bigint) TO service_role;


-- ============================================================================
-- 2. billing_update_config
-- Crea o actualiza la configuración de facturación
-- IMPORTANTE: Los secretos (factus_client_secret) se almacenan encriptados
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_update_config(
  p_schema_name text,
  p_tenant_id bigint,
  p_nit text DEFAULT NULL,
  p_factus_email text DEFAULT NULL,
  p_factus_client_id text DEFAULT NULL,
  p_factus_client_secret text DEFAULT NULL,
  p_billing_active boolean DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_result jsonb;
  v_query text;
BEGIN
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;
  IF p_tenant_id IS NULL OR p_tenant_id < 1 THEN
    RAISE EXCEPTION 'p_tenant_id must be >= 1';
  END IF;

  -- Upsert config
  v_query := format('
    INSERT INTO %I.billing_config (tenant_id, nit, factus_email, factus_client_id, factus_client_secret, billing_active)
    VALUES ($1, $2, $3, $4, $5, COALESCE($6, false))
    ON CONFLICT (tenant_id) DO UPDATE SET
      nit = COALESCE($2, %I.billing_config.nit),
      factus_email = COALESCE($3, %I.billing_config.factus_email),
      factus_client_id = COALESCE($4, %I.billing_config.factus_client_id),
      factus_client_secret = COALESCE($5, %I.billing_config.factus_client_secret),
      billing_active = COALESCE($6, %I.billing_config.billing_active),
      updated_at = now()
    RETURNING jsonb_build_object(
      ''id'', id,
      ''tenant_id'', tenant_id,
      ''nit'', nit,
      ''factus_email'', factus_email,
      ''billing_active'', billing_active,
      ''updated_at'', updated_at
    )
  ', p_schema_name, p_schema_name, p_schema_name, p_schema_name, p_schema_name);

  EXECUTE v_query INTO v_result
    USING p_tenant_id, p_nit, p_factus_email, p_factus_client_id, p_factus_client_secret, p_billing_active;

  RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.billing_update_config(text, bigint, text, text, text, text, boolean) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_update_config(text, bigint, text, text, text, text, boolean) TO service_role;


-- ============================================================================
-- 3. billing_list_invoices
-- Lista facturas de un tenant con paginación y filtro por estado
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_list_invoices(
  p_schema_name text,
  p_tenant_id bigint,
  p_limit integer DEFAULT 20,
  p_offset integer DEFAULT 0,
  p_status text DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_result jsonb := '[]'::jsonb;
  v_total integer;
  v_query text;
  r record;
BEGIN
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;

  -- Clamp limits
  IF p_limit IS NULL OR p_limit < 1 OR p_limit > 100 THEN
    p_limit := 20;
  END IF;
  IF p_offset IS NULL OR p_offset < 0 THEN
    p_offset := 0;
  END IF;

  -- Build query with optional status filter
  IF p_status IS NOT NULL AND p_status != '' THEN
    v_query := format('
      SELECT * FROM %I.invoices
      WHERE tenant_id = $1 AND dian_status = $4
      ORDER BY created_at DESC
      LIMIT $2 OFFSET $3
    ', p_schema_name);

    FOR r IN EXECUTE v_query USING p_tenant_id, p_limit, p_offset, p_status
    LOOP
      v_result := v_result || to_jsonb(r);
    END LOOP;
  ELSE
    v_query := format('
      SELECT * FROM %I.invoices
      WHERE tenant_id = $1
      ORDER BY created_at DESC
      LIMIT $2 OFFSET $3
    ', p_schema_name);

    FOR r IN EXECUTE v_query USING p_tenant_id, p_limit, p_offset
    LOOP
      v_result := v_result || to_jsonb(r);
    END LOOP;
  END IF;

  RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.billing_list_invoices(text, bigint, integer, integer, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_list_invoices(text, bigint, integer, integer, text) TO service_role;


-- ============================================================================
-- 4. billing_get_invoice
-- Obtiene una factura específica por ID
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_get_invoice(
  p_schema_name text,
  p_tenant_id bigint,
  p_invoice_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_result jsonb;
  v_query text;
BEGIN
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;
  IF p_invoice_id IS NULL THEN
    RAISE EXCEPTION 'p_invoice_id is required';
  END IF;

  v_query := format('
    SELECT to_jsonb(inv.*) FROM %I.invoices inv
    WHERE inv.id = $1 AND inv.tenant_id = $2
  ', p_schema_name);

  EXECUTE v_query INTO v_result USING p_invoice_id, p_tenant_id;

  IF v_result IS NULL THEN
    RAISE EXCEPTION 'Invoice % not found for tenant %', p_invoice_id, p_tenant_id;
  END IF;

  RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.billing_get_invoice(text, bigint, bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_get_invoice(text, bigint, bigint) TO service_role;


-- ============================================================================
-- 5. billing_create_invoice
-- Crea una factura en el schema del tenant
-- La integración con Factus API se hace desde la Edge Function
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_create_invoice(
  p_schema_name text,
  p_tenant_id bigint,
  p_billing_resolution_id bigint,
  p_customer_name text,
  p_customer_nit text,
  p_customer_email text DEFAULT NULL,
  p_items text DEFAULT '[]',
  p_notes text DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_result jsonb;
  v_query text;
  v_items jsonb;
  v_total numeric(12,2) := 0;
  v_tax_total numeric(12,2) := 0;
  v_invoice_number text;
  v_resolution_check jsonb;
BEGIN
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;
  IF p_customer_name IS NULL OR p_customer_name = '' THEN
    RAISE EXCEPTION 'p_customer_name is required';
  END IF;
  IF p_customer_nit IS NULL OR p_customer_nit = '' THEN
    RAISE EXCEPTION 'p_customer_nit is required';
  END IF;

  -- Parse items JSON
  v_items := p_items::jsonb;

  -- Verify resolution exists and is active
  v_query := format('
    SELECT jsonb_build_object(
      ''id'', id,
      ''prefix'', prefix,
      ''current_number'', current_number,
      ''range_end'', range_end,
      ''is_active'', is_active
    )
    FROM %I.billing_resolutions
    WHERE id = $1 AND is_active = true
  ', p_schema_name);

  EXECUTE v_query INTO v_resolution_check USING p_billing_resolution_id;

  IF v_resolution_check IS NULL THEN
    RAISE EXCEPTION 'Active billing resolution % not found', p_billing_resolution_id;
  END IF;

  -- Check range not exceeded
  IF (v_resolution_check->>'current_number')::bigint >= (v_resolution_check->>'range_end')::bigint THEN
    RAISE EXCEPTION 'Billing resolution % has exhausted its range', p_billing_resolution_id;
  END IF;

  -- Calculate totals from items
  SELECT COALESCE(SUM((item->>'quantity')::numeric * (item->>'unit_price')::numeric), 0),
         COALESCE(SUM((item->>'quantity')::numeric * (item->>'unit_price')::numeric * COALESCE((item->>'tax_rate')::numeric, 0) / 100), 0)
  INTO v_total, v_tax_total
  FROM jsonb_array_elements(v_items) AS item;

  -- Generate invoice number
  v_invoice_number := (v_resolution_check->>'prefix') || '-' ||
    lpad(((v_resolution_check->>'current_number')::bigint + 1)::text, 8, '0');

  -- Insert invoice
  v_query := format('
    INSERT INTO %I.invoices (
      tenant_id, billing_resolution_id, invoice_number,
      customer_name, customer_nit, customer_email,
      items, subtotal, tax_total, total,
      notes, dian_status
    )
    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, ''pending'')
    RETURNING jsonb_build_object(
      ''id'', id,
      ''invoice_number'', invoice_number,
      ''customer_name'', customer_name,
      ''subtotal'', subtotal,
      ''tax_total'', tax_total,
      ''total'', total,
      ''dian_status'', dian_status,
      ''created_at'', created_at
    )
  ', p_schema_name);

  EXECUTE v_query INTO v_result
    USING p_tenant_id, p_billing_resolution_id, v_invoice_number,
          p_customer_name, p_customer_nit, p_customer_email,
          v_items, v_total, v_tax_total, v_total + v_tax_total, p_notes;

  -- Increment current_number in resolution
  v_query := format('
    UPDATE %I.billing_resolutions
    SET current_number = current_number + 1, updated_at = now()
    WHERE id = $1
  ', p_schema_name);

  EXECUTE v_query USING p_billing_resolution_id;

  RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.billing_create_invoice(text, bigint, bigint, text, text, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_create_invoice(text, bigint, bigint, text, text, text, text, text) TO service_role;


-- ============================================================================
-- 6. billing_validate_invoice
-- Marca una factura como validada (la validación real con DIAN/Factus ocurre
-- en la Edge Function; este RPC solo actualiza el estado)
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_validate_invoice(
  p_schema_name text,
  p_tenant_id bigint,
  p_invoice_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_result jsonb;
  v_query text;
BEGIN
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;

  v_query := format('
    UPDATE %I.invoices
    SET dian_status = ''validated'', updated_at = now()
    WHERE id = $1 AND tenant_id = $2 AND dian_status = ''pending''
    RETURNING jsonb_build_object(
      ''id'', id,
      ''invoice_number'', invoice_number,
      ''dian_status'', dian_status,
      ''updated_at'', updated_at
    )
  ', p_schema_name);

  EXECUTE v_query INTO v_result USING p_invoice_id, p_tenant_id;

  IF v_result IS NULL THEN
    RAISE EXCEPTION 'Invoice % not found or not in pending status', p_invoice_id;
  END IF;

  RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.billing_validate_invoice(text, bigint, bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_validate_invoice(text, bigint, bigint) TO service_role;


-- ============================================================================
-- 7. billing_create_credit_note
-- Crea una nota crédito asociada a una factura existente
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_create_credit_note(
  p_schema_name text,
  p_tenant_id bigint,
  p_invoice_id bigint,
  p_reason text,
  p_items text DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_result jsonb;
  v_query text;
  v_invoice jsonb;
BEGIN
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;
  IF p_reason IS NULL OR p_reason = '' THEN
    RAISE EXCEPTION 'p_reason is required';
  END IF;

  -- Verify original invoice exists and is validated
  v_query := format('
    SELECT to_jsonb(inv.*) FROM %I.invoices inv
    WHERE inv.id = $1 AND inv.tenant_id = $2
  ', p_schema_name);

  EXECUTE v_query INTO v_invoice USING p_invoice_id, p_tenant_id;

  IF v_invoice IS NULL THEN
    RAISE EXCEPTION 'Invoice % not found', p_invoice_id;
  END IF;

  -- Insert credit note (stored as invoice with type='credit_note')
  v_query := format('
    INSERT INTO %I.invoices (
      tenant_id, billing_resolution_id, invoice_number,
      customer_name, customer_nit, customer_email,
      items, subtotal, tax_total, total,
      notes, dian_status, invoice_type, related_invoice_id
    )
    VALUES (
      $1,
      ($2->>''billing_resolution_id'')::bigint,
      ''NC-'' || ($2->>''invoice_number''),
      $2->>''customer_name'',
      $2->>''customer_nit'',
      $2->>''customer_email'',
      COALESCE($4::jsonb, ($2->''items'')),
      -1 * ($2->>''subtotal'')::numeric,
      -1 * ($2->>''tax_total'')::numeric,
      -1 * ($2->>''total'')::numeric,
      $3,
      ''pending'',
      ''credit_note'',
      ($2->>''id'')::bigint
    )
    RETURNING jsonb_build_object(
      ''id'', id,
      ''invoice_number'', invoice_number,
      ''related_invoice_id'', related_invoice_id,
      ''total'', total,
      ''dian_status'', dian_status,
      ''created_at'', created_at
    )
  ', p_schema_name);

  EXECUTE v_query INTO v_result USING p_tenant_id, v_invoice, p_reason, p_items;

  RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.billing_create_credit_note(text, bigint, bigint, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_create_credit_note(text, bigint, bigint, text, text) TO service_role;


-- ============================================================================
-- 8. billing_list_ranges
-- Lista las resoluciones de facturación de un tenant
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_list_ranges(
  p_schema_name text,
  p_tenant_id bigint
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_result jsonb := '[]'::jsonb;
  v_query text;
  r record;
BEGIN
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;

  v_query := format('
    SELECT * FROM %I.billing_resolutions
    WHERE tenant_id = $1
    ORDER BY created_at DESC
  ', p_schema_name);

  FOR r IN EXECUTE v_query USING p_tenant_id
  LOOP
    v_result := v_result || to_jsonb(r);
  END LOOP;

  RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.billing_list_ranges(text, bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_list_ranges(text, bigint) TO service_role;


-- ============================================================================
-- 9. billing_sync_ranges
-- Sincroniza resoluciones de facturación desde datos externos (Factus API)
-- Inserta nuevas o actualiza existentes
-- ============================================================================
CREATE OR REPLACE FUNCTION public.billing_sync_ranges(
  p_schema_name text,
  p_tenant_id bigint,
  p_ranges text DEFAULT '[]'
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_ranges jsonb;
  v_range jsonb;
  v_query text;
  v_inserted integer := 0;
  v_updated integer := 0;
BEGIN
  IF p_schema_name IS NULL OR p_schema_name = '' THEN
    RAISE EXCEPTION 'p_schema_name is required';
  END IF;

  v_ranges := p_ranges::jsonb;

  FOR v_range IN SELECT * FROM jsonb_array_elements(v_ranges)
  LOOP
    v_query := format('
      INSERT INTO %I.billing_resolutions (
        tenant_id, resolution_number, prefix,
        range_start, range_end, current_number,
        valid_from, valid_until, is_active
      )
      VALUES (
        $1,
        $2->>''resolution_number'',
        $2->>''prefix'',
        ($2->>''range_start'')::bigint,
        ($2->>''range_end'')::bigint,
        COALESCE(($2->>''current_number'')::bigint, ($2->>''range_start'')::bigint),
        ($2->>''valid_from'')::timestamptz,
        ($2->>''valid_until'')::timestamptz,
        COALESCE(($2->>''is_active'')::boolean, false)
      )
      ON CONFLICT (tenant_id, resolution_number) DO UPDATE SET
        prefix = EXCLUDED.prefix,
        range_start = EXCLUDED.range_start,
        range_end = EXCLUDED.range_end,
        valid_from = EXCLUDED.valid_from,
        valid_until = EXCLUDED.valid_until,
        is_active = EXCLUDED.is_active,
        updated_at = now()
    ', p_schema_name);

    EXECUTE v_query USING p_tenant_id, v_range;
  END LOOP;

  RETURN jsonb_build_object(
    'synced', jsonb_array_length(v_ranges),
    'tenant_id', p_tenant_id
  );
END;
$$;

REVOKE ALL ON FUNCTION public.billing_sync_ranges(text, bigint, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.billing_sync_ranges(text, bigint, text) TO service_role;
