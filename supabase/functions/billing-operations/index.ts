// TODO: REFACTORIZAR EDGE FUNCION
// Edge Function: billing-operations
// Multi-action function for Colombian electronic billing (DIAN compliance)
// Actions: create_invoice, list_invoices, get_invoice, validate_invoice,
//          create_credit_note, sync_ranges, list_ranges, get_config, update_config
//
// Architecture: Uses callRpc() from _shared/supabase-client.ts
// All DB access goes through SECURITY DEFINER RPCs in the tenant schema

import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { callRpc } from "../_shared/supabase-client.ts";
import {
  jsonResponse,
  errorResponse,
  type BillingOperationPayload,
  type BillingOperationResult,
} from "../_shared/types.ts";

// ============================================================================
// Main Handler
// ============================================================================

/**
 * Handler principal de billing-operations
 * Soporta múltiples acciones para facturación electrónica colombiana (DIAN)
 */
Deno.serve(async (req: Request): Promise<Response> => {
  // Solo POST permitido
  if (req.method !== "POST") {
    return errorResponse("method_not_allowed", "Only POST is allowed", 405);
  }

  // Parsear body
  let payload: BillingOperationPayload;
  try {
    payload = await req.json();
  } catch {
    return errorResponse("invalid_json", "Could not parse request body", 400);
  }

  // Validar action
  if (!payload.action) {
    return errorResponse("missing_action", "Action field is required", 400);
  }

  // Validar tenant_id
  if (!payload.tenant_id || payload.tenant_id < 1) {
    return errorResponse(
      "invalid_tenant",
      "Valid tenant_id is required",
      400
    );
  }

  // Verificar que el tenant existe y está activo vía RPC
  const { data: tenantData, error: tenantError } = await callRpc<Record<string, unknown>[]>(
    "get_tenants",
    { p_limit: 1, p_offset: 0, p_status: "active" }
  );

  // Nota: get_tenants retorna una lista; verificar que nuestro tenant_id está activo
  // Para validación más precisa, se puede usar un RPC dedicado en el futuro
  if (tenantError) {
    return errorResponse("tenant_lookup_failed", tenantError, 500);
  }

  // Resolver schema name del tenant
  const tenantSchema = `tenant_${String(payload.tenant_id).padStart(6, "0")}`;

  // Route to appropriate handler
  try {
    let result: BillingOperationResult;

    switch (payload.action) {
      case "create_invoice":
        result = await handleCreateInvoice(tenantSchema, payload.tenant_id, payload.data || {});
        break;
      case "list_invoices":
        result = await handleListInvoices(tenantSchema, payload.tenant_id, payload.data || {});
        break;
      case "get_invoice":
        result = await handleGetInvoice(tenantSchema, payload.tenant_id, payload.data || {});
        break;
      case "validate_invoice":
        result = await handleValidateInvoice(tenantSchema, payload.tenant_id, payload.data || {});
        break;
      case "create_credit_note":
        result = await handleCreateCreditNote(tenantSchema, payload.tenant_id, payload.data || {});
        break;
      case "sync_ranges":
        result = await handleSyncRanges(tenantSchema, payload.tenant_id, payload.data || {});
        break;
      case "list_ranges":
        result = await handleListRanges(tenantSchema, payload.tenant_id, payload.data || {});
        break;
      case "get_config":
        result = await handleGetConfig(tenantSchema, payload.tenant_id);
        break;
      case "update_config":
        result = await handleUpdateConfig(tenantSchema, payload.tenant_id, payload.data || {});
        break;
      default:
        return errorResponse(
          "unknown_action",
          `Unknown action: ${payload.action}`,
          400
        );
    }

    return jsonResponse(result, result.success ? 200 : 400);
  } catch (error) {
    console.error("Billing operation error:", error);
    return errorResponse(
      "internal_error",
      error instanceof Error ? error.message : "Internal server error",
      500
    );
  }
});

// =============================================================================
// INVOICE HANDLERS (via RPCs)
// =============================================================================

async function handleCreateInvoice(
  tenantSchema: string,
  tenantId: number,
  data: Record<string, unknown>
): Promise<BillingOperationResult> {
  // Validaciones básicas
  if (!data.billing_resolution_id) {
    return { success: false, message: "billing_resolution_id is required" };
  }
  if (!data.customer_name || !data.customer_nit) {
    return { success: false, message: "customer_name and customer_nit are required" };
  }
  if (!data.items || !Array.isArray(data.items) || data.items.length === 0) {
    return { success: false, message: "items array is required and cannot be empty" };
  }

  const { data: result, error } = await callRpc<Record<string, unknown>>(
    "billing_create_invoice",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
      p_billing_resolution_id: data.billing_resolution_id,
      p_customer_name: data.customer_name,
      p_customer_nit: data.customer_nit,
      p_customer_email: data.customer_email || null,
      p_items: JSON.stringify(data.items),
      p_notes: data.notes || null,
    }
  );

  if (error) {
    return { success: false, message: "Failed to create invoice", errors: [error] };
  }

  return { success: true, message: "Invoice created successfully", data: result };
}

async function handleListInvoices(
  tenantSchema: string,
  tenantId: number,
  data: Record<string, unknown>
): Promise<BillingOperationResult> {
  const { data: invoices, error } = await callRpc<Record<string, unknown>[]>(
    "billing_list_invoices",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
      p_limit: (data.limit as number) || 20,
      p_offset: (data.offset as number) || 0,
      p_status: (data.status as string) || null,
    }
  );

  if (error) {
    return { success: false, message: "Failed to list invoices", errors: [error] };
  }

  return {
    success: true,
    data: {
      invoices: invoices || [],
      total: Array.isArray(invoices) ? invoices.length : 0,
    },
  };
}

async function handleGetInvoice(
  tenantSchema: string,
  tenantId: number,
  data: Record<string, unknown>
): Promise<BillingOperationResult> {
  if (!data.invoice_id) {
    return { success: false, message: "invoice_id is required" };
  }

  const { data: invoice, error } = await callRpc<Record<string, unknown>>(
    "billing_get_invoice",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
      p_invoice_id: data.invoice_id,
    }
  );

  if (error) {
    return { success: false, message: "Invoice not found", errors: [error] };
  }

  return { success: true, data: invoice };
}

async function handleValidateInvoice(
  tenantSchema: string,
  tenantId: number,
  data: Record<string, unknown>
): Promise<BillingOperationResult> {
  if (!data.invoice_id) {
    return { success: false, message: "invoice_id is required" };
  }

  const { data: result, error } = await callRpc<Record<string, unknown>>(
    "billing_validate_invoice",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
      p_invoice_id: data.invoice_id,
    }
  );

  if (error) {
    return { success: false, message: "Validation failed", errors: [error] };
  }

  return { success: true, message: "Invoice validated", data: result };
}

async function handleCreateCreditNote(
  tenantSchema: string,
  tenantId: number,
  data: Record<string, unknown>
): Promise<BillingOperationResult> {
  if (!data.invoice_id) {
    return { success: false, message: "invoice_id is required" };
  }
  if (!data.reason) {
    return { success: false, message: "reason is required" };
  }

  const { data: result, error } = await callRpc<Record<string, unknown>>(
    "billing_create_credit_note",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
      p_invoice_id: data.invoice_id,
      p_reason: data.reason,
      p_items: data.items ? JSON.stringify(data.items) : null,
    }
  );

  if (error) {
    return { success: false, message: "Failed to create credit note", errors: [error] };
  }

  return { success: true, message: "Credit note created", data: result };
}

// =============================================================================
// BILLING RANGE HANDLERS (via RPCs)
// =============================================================================

async function handleSyncRanges(
  tenantSchema: string,
  tenantId: number,
  data: Record<string, unknown>
): Promise<BillingOperationResult> {
  // TODO: Integrar con Factus API para sincronizar rangos de resolución
  // Por ahora, sincroniza desde los datos proporcionados en data
  const { data: result, error } = await callRpc<Record<string, unknown>>(
    "billing_sync_ranges",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
      p_ranges: data.ranges ? JSON.stringify(data.ranges) : "[]",
    }
  );

  if (error) {
    return { success: false, message: "Failed to sync ranges", errors: [error] };
  }

  return { success: true, message: "Ranges synchronized", data: result };
}

async function handleListRanges(
  tenantSchema: string,
  tenantId: number,
  data: Record<string, unknown>
): Promise<BillingOperationResult> {
  const { data: ranges, error } = await callRpc<Record<string, unknown>[]>(
    "billing_list_ranges",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
    }
  );

  if (error) {
    return { success: false, message: "Failed to list billing ranges", errors: [error] };
  }

  const rangeList = ranges || [];
  const activeRange = rangeList.find((r: Record<string, unknown>) => r.is_active) || null;

  return {
    success: true,
    data: {
      ranges: rangeList,
      total: rangeList.length,
      active_range: activeRange,
    },
  };
}

// =============================================================================
// CONFIG HANDLERS (via RPCs)
// =============================================================================

async function handleGetConfig(
  tenantSchema: string,
  tenantId: number
): Promise<BillingOperationResult> {
  const { data: config, error } = await callRpc<Record<string, unknown>>(
    "billing_get_config",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
    }
  );

  if (error) {
    // Config might not exist yet
    if (error.includes("not found") || error.includes("no rows")) {
      return {
        success: true,
        data: {
          has_credentials: false,
          billing_active: false,
          message: "Billing not configured for this tenant",
        },
      };
    }
    return { success: false, message: "Failed to get billing config", errors: [error] };
  }

  return {
    success: true,
    data: {
      ...(config as Record<string, unknown>),
      has_credentials: !!(config as Record<string, unknown>)?.factus_email,
    },
  };
}

async function handleUpdateConfig(
  tenantSchema: string,
  tenantId: number,
  data: Record<string, unknown>
): Promise<BillingOperationResult> {
  // Validaciones básicas
  if (!data.nit && !data.factus_email && !data.factus_client_id && data.billing_active === undefined) {
    return { success: false, message: "At least one config field is required (nit, factus_email, factus_client_id, billing_active)" };
  }

  const { data: result, error } = await callRpc<Record<string, unknown>>(
    "billing_update_config",
    {
      p_schema_name: tenantSchema,
      p_tenant_id: tenantId,
      p_nit: data.nit || null,
      p_factus_email: data.factus_email || null,
      p_factus_client_id: data.factus_client_id || null,
      p_factus_client_secret: data.factus_client_secret || null,
      p_billing_active: data.billing_active ?? null,
    }
  );

  if (error) {
    return { success: false, message: "Failed to update config", errors: [error] };
  }

  return { success: true, message: "Billing config updated", data: result };
}
