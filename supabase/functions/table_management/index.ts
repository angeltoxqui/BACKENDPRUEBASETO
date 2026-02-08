// Edge Function: table_management
// Multi-action function for tenant table (mesa) operations
// Actions: list, create, update, update_status
//
// Architecture: Uses callRpc() from _shared/supabase-client.ts
// All DB access goes through SECURITY DEFINER RPCs in the tenant schema

import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { callRpc } from "../_shared/supabase-client.ts";
import {
  jsonResponse,
  errorResponse,
  type TableManagementPayload,
  type TableOperationResult,
} from "../_shared/types.ts";

// ============================================================================
// Main Handler
// ============================================================================

Deno.serve(async (req: Request): Promise<Response> => {
  if (req.method !== "POST") {
    return errorResponse("method_not_allowed", "Only POST is allowed", 405);
  }

  let payload: TableManagementPayload;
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
    let result: TableOperationResult;

    switch (action) {
      case "list": {
        const { data, error } = await callRpc("get_tenant_tables", {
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
        if (!("nombre" in payload) || !payload.nombre) {
          return errorResponse("missing_fields", "nombre is required", 400);
        }
        const { data, error } = await callRpc("create_tenant_table", {
          p_tenant_id: tenant_id,
          p_nombre: payload.nombre,
          p_notas: payload.notas ?? null,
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
        if (!("mesa_id" in payload) || !payload.mesa_id) {
          return errorResponse("missing_fields", "mesa_id is required", 400);
        }
        const { data, error } = await callRpc("update_tenant_table", {
          p_tenant_id: tenant_id,
          p_table_id: payload.mesa_id,
          p_nombre: payload.nombre ?? null,
          p_notas: payload.notas ?? null,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          mesa_id: payload.mesa_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      case "update_status": {
        if (!("mesa_id" in payload) || !payload.mesa_id || payload.ocupada === undefined) {
          return errorResponse("missing_fields", "mesa_id and ocupada are required", 400);
        }
        const { data, error } = await callRpc("update_tenant_table_status", {
          p_tenant_id: tenant_id,
          p_table_id: payload.mesa_id,
          p_ocupada: payload.ocupada,
        });
        result = {
          success: !error,
          action,
          tenant_id,
          mesa_id: payload.mesa_id,
          data: data,
          error: error ?? undefined,
        };
        break;
      }

      default:
        return errorResponse(
          "invalid_action",
          `Unknown action: ${action}. Valid: list, create, update, update_status`,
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
    console.error(`table_management error:`, err);
    return errorResponse("internal_error", String(err), 500);
  }
});
