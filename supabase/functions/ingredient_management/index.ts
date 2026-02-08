// Edge Function: ingredient_management
// Multi-action function for tenant ingredient (insumo) operations
// Actions: list, create, update, delete, adjust_stock
//
// Architecture: Uses callRpc() from _shared/supabase-client.ts
// All DB access goes through SECURITY DEFINER RPCs in the tenant schema

import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { callRpc } from "../_shared/supabase-client.ts";
import {
  jsonResponse,
  errorResponse,
  type IngredientManagementPayload,
  type IngredientOperationResult,
} from "../_shared/types.ts";

// ============================================================================
// Main Handler
// ============================================================================

Deno.serve(async (req: Request): Promise<Response> => {
  if (req.method !== "POST") {
    return errorResponse("method_not_allowed", "Only POST is allowed", 405);
  }

  let payload: IngredientManagementPayload;
  try {
    payload = await req.json();
  } catch {
    return errorResponse("invalid_json", "Request body must be valid JSON", 400);
  }

  const { action, tenant_id } = payload;

  if (!action || !tenant_id) {
    return errorResponse("missing_fields", "action and tenant_id are required", 400);
  }

  try {
    let result: IngredientOperationResult;

    switch (action) {
      case "list": {
        const { data, error } = await callRpc("get_tenant_ingredients", {
          p_tenant_id: tenant_id,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      case "create": {
        if (!("nombre" in payload) || !payload.nombre || !("unidad_medida" in payload)) {
          return errorResponse("missing_fields", "nombre and unidad_medida are required", 400);
        }
        const { data, error } = await callRpc("create_tenant_ingredient", {
          p_tenant_id: tenant_id,
          p_nombre: payload.nombre,
          p_unidad_medida: payload.unidad_medida,
          p_costo: payload.costo ?? 0,
          p_stock_actual: payload.stock_actual ?? 0,
          p_nota: payload.nota ?? null,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      case "update": {
        if (!("insumo_id" in payload) || !payload.insumo_id) {
          return errorResponse("missing_fields", "insumo_id is required", 400);
        }
        const { data, error } = await callRpc("update_tenant_ingredient", {
          p_tenant_id: tenant_id,
          p_ingredient_id: payload.insumo_id,
          p_nombre: payload.nombre ?? null,
          p_unidad_medida: payload.unidad_medida ?? null,
          p_costo: payload.costo ?? null,
          p_nota: payload.nota ?? null,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          insumo_id: payload.insumo_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      case "delete": {
        if (!("insumo_id" in payload) || !payload.insumo_id) {
          return errorResponse("missing_fields", "insumo_id is required", 400);
        }
        const { data, error } = await callRpc("delete_tenant_ingredient", {
          p_tenant_id: tenant_id,
          p_ingredient_id: payload.insumo_id,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          insumo_id: payload.insumo_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      case "adjust_stock": {
        if (!("insumo_id" in payload) || !payload.insumo_id || payload.cantidad === undefined) {
          return errorResponse("missing_fields", "insumo_id and cantidad are required", 400);
        }
        const operation = payload.cantidad >= 0 ? "add" : "subtract";
        const qty = Math.abs(payload.cantidad);
        const { data, error } = await callRpc("adjust_tenant_ingredient_stock", {
          p_tenant_id: tenant_id,
          p_ingredient_id: payload.insumo_id,
          p_quantity: qty,
          p_operation: operation,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          insumo_id: payload.insumo_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      default:
        return errorResponse(
          "invalid_action",
          `Unknown action: ${action}. Valid: list, create, update, delete, adjust_stock`,
          400
        );
    }

    // Check for RPC-level errors in data
    if (result.data && typeof result.data === "object" && "error" in (result.data as Record<string, unknown>)) {
      const rpcError = (result.data as Record<string, unknown>).error as string;
      return jsonResponse({ ...result, success: false, error: rpcError }, 400);
    }

    return jsonResponse(result, result.success ? 200 : 400);
  } catch (err) {
    console.error(`ingredient_management error:`, err);
    return errorResponse("internal_error", String(err), 500);
  }
});
