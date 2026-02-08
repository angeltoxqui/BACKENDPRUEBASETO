// Edge Function: product_management
// Multi-action function for tenant product (producto) operations
// Actions: list, create, update, delete
//
// Architecture: Uses callRpc() from _shared/supabase-client.ts
// All DB access goes through SECURITY DEFINER RPCs in the tenant schema

import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { callRpc } from "../_shared/supabase-client.ts";
import {
  jsonResponse,
  errorResponse,
  type ProductManagementPayload,
  type ProductOperationResult,
} from "../_shared/types.ts";

// ============================================================================
// Main Handler
// ============================================================================

Deno.serve(async (req: Request): Promise<Response> => {
  if (req.method !== "POST") {
    return errorResponse("method_not_allowed", "Only POST is allowed", 405);
  }

  let payload: ProductManagementPayload;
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
    let result: ProductOperationResult;

    switch (action) {
      case "list": {
        const { data, error } = await callRpc("get_tenant_products", {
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
        if (!("nombre" in payload) || !payload.nombre || payload.precio === undefined) {
          return errorResponse("missing_fields", "nombre and precio are required", 400);
        }
        // Convert receta to ingredientes jsonb format for the RPC
        const ingredientes = (payload.receta ?? []).map((r) => ({
          insumo_id: r.insumo_id,
          cantidad_requerida: r.cantidad,
        }));
        const { data, error } = await callRpc("create_tenant_product", {
          p_tenant_id: tenant_id,
          p_nombre: payload.nombre,
          p_precio: payload.precio,
          p_nota: payload.nota ?? null,
          p_ingredientes: JSON.stringify(ingredientes),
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
        if (!("producto_id" in payload) || !payload.producto_id) {
          return errorResponse("missing_fields", "producto_id is required", 400);
        }
        const { data, error } = await callRpc("update_tenant_product", {
          p_tenant_id: tenant_id,
          p_product_id: payload.producto_id,
          p_nombre: payload.nombre ?? null,
          p_precio: payload.precio ?? null,
          p_nota: payload.nota ?? null,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          producto_id: payload.producto_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      case "delete": {
        if (!("producto_id" in payload) || !payload.producto_id) {
          return errorResponse("missing_fields", "producto_id is required", 400);
        }
        const { data, error } = await callRpc("delete_tenant_product", {
          p_tenant_id: tenant_id,
          p_product_id: payload.producto_id,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          producto_id: payload.producto_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      default:
        return errorResponse(
          "invalid_action",
          `Unknown action: ${action}. Valid: list, create, update, delete`,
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
    console.error(`product_management error:`, err);
    return errorResponse("internal_error", String(err), 500);
  }
});
