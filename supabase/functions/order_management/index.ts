// Edge Function: order_management
// Multi-action function for tenant order (orden) operations
// Actions: list, create, update_status, add_item, pay
//
// Architecture: Uses callRpc() from _shared/supabase-client.ts
// All DB access goes through SECURITY DEFINER RPCs in the tenant schema

import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { callRpc } from "../_shared/supabase-client.ts";
import {
  jsonResponse,
  errorResponse,
  type OrderManagementPayload,
  type OrderOperationResult,
} from "../_shared/types.ts";

// ============================================================================
// Main Handler
// ============================================================================

Deno.serve(async (req: Request): Promise<Response> => {
  if (req.method !== "POST") {
    return errorResponse("method_not_allowed", "Only POST is allowed", 405);
  }

  let payload: OrderManagementPayload;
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
    let result: OrderOperationResult;

    switch (action) {
      case "list": {
        const { data, error } = await callRpc("get_tenant_orders", {
          p_tenant_id: tenant_id,
          p_estado: payload.estado ?? null,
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
        if (!("mesa_id" in payload) || !payload.mesa_id) {
          return errorResponse("missing_fields", "mesa_id is required", 400);
        }
        // Create order first
        const { data: orderData, error: orderError } = await callRpc("create_tenant_order", {
          p_tenant_id: tenant_id,
          p_mesa_id: payload.mesa_id,
        });

        if (orderError) {
          result = { success: false, action, tenant_id, error: orderError };
          break;
        }

        // Check for RPC-level error
        const orderResult = orderData as Record<string, unknown> | null;
        if (orderResult && "error" in orderResult) {
          result = { success: false, action, tenant_id, error: orderResult.error as string };
          break;
        }

        const ordenId = orderResult?.orden_id as number;

        // Add initial items if provided
        if (payload.items && payload.items.length > 0) {
          for (const item of payload.items) {
            await callRpc("add_item_to_tenant_order", {
              p_tenant_id: tenant_id,
              p_order_id: ordenId,
              p_producto_id: item.producto_id,
              p_cantidad: item.cantidad,
              p_nota: item.nota ?? null,
            });
          }
        }

        result = {
          success: true,
          action,
          tenant_id,
          orden_id: ordenId,
          data: orderData,
        };
        break;
      }

      case "update_status": {
        if (!("orden_id" in payload) || !payload.orden_id || !("estado" in payload)) {
          return errorResponse("missing_fields", "orden_id and estado are required", 400);
        }
        const { data, error } = await callRpc("update_tenant_order_status", {
          p_tenant_id: tenant_id,
          p_order_id: payload.orden_id,
          p_estado: payload.estado,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          orden_id: payload.orden_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      case "add_item": {
        if (!("orden_id" in payload) || !payload.orden_id || !("producto_id" in payload)) {
          return errorResponse("missing_fields", "orden_id and producto_id are required", 400);
        }
        const { data, error } = await callRpc("add_item_to_tenant_order", {
          p_tenant_id: tenant_id,
          p_order_id: payload.orden_id,
          p_producto_id: payload.producto_id,
          p_cantidad: payload.cantidad ?? 1,
          p_nota: payload.nota ?? null,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          orden_id: payload.orden_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      case "pay": {
        if (!("orden_id" in payload) || !payload.orden_id) {
          return errorResponse("missing_fields", "orden_id is required", 400);
        }
        const { data, error } = await callRpc("pay_tenant_order", {
          p_tenant_id: tenant_id,
          p_order_id: payload.orden_id,
          p_propina: payload.propina ?? 0,
          p_metodo_pago: payload.tipo_pago ?? "efectivo",
          p_factura_electronica: payload.es_factura_electronica ?? false,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          orden_id: payload.orden_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      default:
        return errorResponse(
          "invalid_action",
          `Unknown action: ${action}. Valid: list, create, update_status, add_item, pay`,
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
    console.error(`order_management error:`, err);
    return errorResponse("internal_error", String(err), 500);
  }
});
