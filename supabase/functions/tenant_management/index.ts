// Edge Function: tenant_management
// Multi-action function for tenant lifecycle management
// Actions: create, update, pause, resume, delete

import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { callRpc } from "../_shared/supabase-client.ts";
import {
  TenantManagementPayload,
  TenantOperationResult,
  CreateStoreTenantResult,
  jsonResponse,
  errorResponse,
} from "../_shared/types.ts";

/**
 * Handler principal de tenant_management
 * Soporta múltiples acciones via POST con { action: "create"|"update"|"pause"|"resume"|"delete", ... }
 */
Deno.serve(async (req: Request): Promise<Response> => {
  // Solo POST permitido
  if (req.method !== "POST") {
    return errorResponse("method_not_allowed", "Only POST is allowed", 405);
  }

  // Parsear body
  let payload: TenantManagementPayload;
  try {
    payload = await req.json();
  } catch {
    return errorResponse("invalid_json", "Could not parse request body", 400);
  }

  // Validar campos requeridos
  if (!payload.action) {
    return errorResponse("missing_action", "action is required", 400);
  }
  if (typeof payload.tenant_id !== "number" || payload.tenant_id < 1) {
    return errorResponse("invalid_tenant_id", "tenant_id must be a positive number", 400);
  }

  // Router de acciones
  switch (payload.action) {
    case "create":
      return handleCreate(payload);
    case "update":
      return handleUpdate(payload);
    case "pause":
      return handlePause(payload);
    case "resume":
      return handleResume(payload);
    default:
      return errorResponse(
        "invalid_action",
        `Unknown action: ${payload.action}. Valid: create, update, pause, resume`,
        400
      );
  }
});

// ============================================================================
// Action Handlers
// ============================================================================

/**
 * CREATE: Crear nuevo tenant con schema y tablas
 */
async function handleCreate(payload: TenantManagementPayload): Promise<Response> {
  if (payload.action !== "create") return errorResponse("invalid_action", "", 400);

  const { tenant_id, name, plan, owner_user_id, admin_name, admin_email } = payload;

  if (!name) {
    return errorResponse("missing_name", "name is required for create action", 400);
  }

  const rpcPayload = {
    p_tenant_id: tenant_id,
    p_name: name,
    p_plan: plan || "basic",
    p_owner_user_id: owner_user_id || null,
    p_admin_name: admin_name || null,
    p_admin_email: admin_email || null,
  };

  const { data, error, status } = await callRpc<CreateStoreTenantResult>(
    "create_store_tenant",
    rpcPayload
  );

  if (error) {
    return jsonResponse(
      { success: false, action: "create", tenant_id, error } as TenantOperationResult,
      status
    );
  }

  return jsonResponse({
    success: true,
    action: "create",
    tenant_id,
    schema_name: data?.schema_name,
    data,
  } as TenantOperationResult);
}

/**
 * UPDATE: Actualizar metadata del tenant (nombre, plan, meta)
 */
async function handleUpdate(payload: TenantManagementPayload): Promise<Response> {
  if (payload.action !== "update") return errorResponse("invalid_action", "", 400);

  const { tenant_id, name, plan, meta } = payload;

  // Construir payload solo con campos proporcionados
  const rpcPayload: Record<string, unknown> = { p_tenant_id: tenant_id };
  if (name !== undefined) rpcPayload.p_name = name;
  if (plan !== undefined) rpcPayload.p_plan = plan;
  if (meta !== undefined) rpcPayload.p_meta = meta;

  const { data, error, status } = await callRpc("update_store_tenant", rpcPayload);

  if (error) {
    return jsonResponse(
      { success: false, action: "update", tenant_id, error } as TenantOperationResult,
      status
    );
  }

  return jsonResponse({
    success: true,
    action: "update",
    tenant_id,
    data,
  } as TenantOperationResult);
}

/**
 * PAUSE: Suspender tenant (status = 'suspended')
 */
async function handlePause(payload: TenantManagementPayload): Promise<Response> {
  if (payload.action !== "pause") return errorResponse("invalid_action", "", 400);

  const { tenant_id } = payload;
  const reason = "reason" in payload ? payload.reason : undefined;

  const { data, error, status } = await callRpc("pause_store_tenant", {
    p_tenant_id: tenant_id,
    p_reason: reason || null,
  });

  if (error) {
    // Better error categorization
    let errorCode = "pause_failed";
    if (error.includes("does not exist")) errorCode = "tenant_not_found";
    if (error.includes("already suspended")) errorCode = "already_suspended";
    if (error.includes("must be active")) errorCode = "not_active";
    
    return jsonResponse(
      { 
        success: false, 
        action: "pause", 
        tenant_id, 
        error,
        error_code: errorCode,
        hint: error.includes("already suspended") ? "Tenant is already suspended, no action needed" : undefined
      } as TenantOperationResult,
      status
    );
  }

  return jsonResponse({
    success: true,
    action: "pause",
    tenant_id,
    data,
  } as TenantOperationResult);
}

/**
 * RESUME: Reactivar tenant (status = 'active')
 */
async function handleResume(payload: TenantManagementPayload): Promise<Response> {
  if (payload.action !== "resume") return errorResponse("invalid_action", "", 400);

  const { tenant_id } = payload;

  const { data, error, status } = await callRpc("resume_store_tenant", {
    p_tenant_id: tenant_id,
  });

  if (error) {
    // Better error categorization
    let errorCode = "resume_failed";
    if (error.includes("does not exist")) errorCode = "tenant_not_found";
    if (error.includes("already active")) errorCode = "already_active";
    if (error.includes("must be suspended")) errorCode = "not_suspended";
    
    return jsonResponse(
      { 
        success: false, 
        action: "resume", 
        tenant_id, 
        error,
        error_code: errorCode,
        hint: error.includes("already active") ? "Tenant is already active, no action needed" : undefined
      } as TenantOperationResult,
      status
    );
  }

  return jsonResponse({
    success: true,
    action: "resume",
    tenant_id,
    data,
  } as TenantOperationResult);
}

/* To invoke locally:

  1. Run `supabase start`
  2. Make HTTP requests:

  # CREATE
  curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
    -H 'Authorization: Bearer <SERVICE_ROLE_KEY>' \
    -H 'Content-Type: application/json' \
    -d '{"action":"create","tenant_id":1,"name":"Mi Tienda","plan":"basic"}'

  # UPDATE
  curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
    -H 'Authorization: Bearer <SERVICE_ROLE_KEY>' \
    -H 'Content-Type: application/json' \
    -d '{"action":"update","tenant_id":1,"plan":"pro"}'

  # PAUSE
  curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
    -H 'Authorization: Bearer <SERVICE_ROLE_KEY>' \
    -H 'Content-Type: application/json' \
    -d '{"action":"pause","tenant_id":1,"reason":"Non-payment"}'

  # RESUME
  curl -X POST 'http://127.0.0.1:54321/functions/v1/tenant_management' \
    -H 'Authorization: Bearer <SERVICE_ROLE_KEY>' \
    -H 'Content-Type: application/json' \
    -d '{"action":"resume","tenant_id":1}'

*/
