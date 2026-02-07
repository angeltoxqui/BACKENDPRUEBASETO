// TODO: REFACTORIZAR EDGE FUNCTION
// Edge Function: auth-operations
// Multi-action function for advanced authentication operations
// Actions: verify_token, refresh_token, change_password, reset_password, resend_verification
//
// Uses _shared/supabase-client.ts for service_role operations
// Creates anon client only for user-context operations (refresh, reset, resend)

import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";
import { supabaseAdmin, getSupabaseUrl } from "../_shared/supabase-client.ts";
import {
  jsonResponse,
  errorResponse,
  type AuthOperationPayload,
  type AuthOperationResult,
} from "../_shared/types.ts";

// ============================================================================
// Helpers
// ============================================================================

/**
 * Crea un cliente Supabase con anon key para operaciones de usuario
 * (refresh_token, reset_password, resend_verification)
 */
function getAnonClient() {
  const anonKey = Deno.env.get("SUPABASE_ANON_KEY") ?? "";
  return createClient(getSupabaseUrl(), anonKey);
}

/**
 * Crea un cliente Supabase con service_role + headers del usuario
 * para operaciones que requieren contexto de usuario autenticado (change_password)
 */
function getServiceClientWithUserToken(token: string) {
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
  return createClient(getSupabaseUrl(), serviceKey, {
    auth: {
      autoRefreshToken: false,
      persistSession: false,
    },
    global: {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  });
}

// ============================================================================
// Main Handler
// ============================================================================

/**
 * Handler principal de auth-operations
 * Soporta múltiples acciones de autenticación avanzada
 */
Deno.serve(async (req: Request): Promise<Response> => {
  // Solo POST permitido
  if (req.method !== "POST") {
    return errorResponse("method_not_allowed", "Only POST is allowed", 405);
  }

  // Parsear body
  let payload: AuthOperationPayload;
  try {
    payload = await req.json();
  } catch {
    return errorResponse("invalid_json", "Could not parse request body", 400);
  }

  // Validar action requerida
  if (!payload.action) {
    return errorResponse("missing_action", "action is required", 400);
  }

  // Router de acciones
  switch (payload.action) {
    case "verify_token":
      return handleVerifyToken(payload, req);
    case "refresh_token":
      return handleRefreshToken(payload);
    case "change_password":
      return handleChangePassword(payload, req);
    case "reset_password":
      return handleResetPassword(payload);
    case "resend_verification":
      return handleResendVerification(payload);
    default:
      return errorResponse(
        "invalid_action",
        `Unknown action: ${payload.action}. Valid: verify_token, refresh_token, change_password, reset_password, resend_verification`,
        400
      );
  }
});

// ============================================================================
// Action Handlers
// ============================================================================

/**
 * VERIFY_TOKEN: Verificar si un access_token es válido
 * Usa supabaseAdmin (service_role) para validar el token del usuario
 */
async function handleVerifyToken(payload: AuthOperationPayload, req: Request): Promise<Response> {
  const authHeader = req.headers.get("Authorization");
  const token = payload.access_token || authHeader?.replace("Bearer ", "");

  if (!token) {
    return jsonResponse({
      success: false,
      action: "verify_token",
      error: "No access_token provided",
      error_code: "missing_token",
    } as AuthOperationResult, 400);
  }

  try {
    // Usar supabaseAdmin (service_role) para verificar el token
    const { data: { user }, error } = await supabaseAdmin.auth.getUser(token);

    if (error || !user) {
      return jsonResponse({
        success: false,
        action: "verify_token",
        error: error?.message || "Invalid token",
        error_code: "invalid_token",
      } as AuthOperationResult, 401);
    }

    return jsonResponse({
      success: true,
      action: "verify_token",
      message: "Token is valid",
      user_id: user.id,
      email: user.email,
      data: {
        email_confirmed: user.email_confirmed_at !== null,
        last_sign_in: user.last_sign_in_at,
        created_at: user.created_at,
      },
    } as AuthOperationResult);

  } catch (error) {
    return jsonResponse({
      success: false,
      action: "verify_token",
      error: error instanceof Error ? error.message : "Unknown error",
      error_code: "verification_failed",
    } as AuthOperationResult, 500);
  }
}

/**
 * REFRESH_TOKEN: Renovar access_token usando refresh_token
 * Usa anon client (operación de usuario, no privilegiada)
 */
async function handleRefreshToken(payload: AuthOperationPayload): Promise<Response> {
  if (!payload.refresh_token) {
    return jsonResponse({
      success: false,
      action: "refresh_token",
      error: "refresh_token is required",
      error_code: "missing_refresh_token",
    } as AuthOperationResult, 400);
  }

  try {
    const supabase = getAnonClient();

    const { data, error } = await supabase.auth.refreshSession({
      refresh_token: payload.refresh_token,
    });

    if (error || !data.session) {
      return jsonResponse({
        success: false,
        action: "refresh_token",
        error: error?.message || "Failed to refresh token",
        error_code: "refresh_failed",
      } as AuthOperationResult, 401);
    }

    return jsonResponse({
      success: true,
      action: "refresh_token",
      message: "Tokens refreshed successfully",
      data: {
        access_token: data.session.access_token,
        refresh_token: data.session.refresh_token,
        expires_in: data.session.expires_in,
        expires_at: data.session.expires_at,
      },
    } as AuthOperationResult);

  } catch (error) {
    return jsonResponse({
      success: false,
      action: "refresh_token",
      error: error instanceof Error ? error.message : "Unknown error",
      error_code: "refresh_error",
    } as AuthOperationResult, 500);
  }
}

/**
 * CHANGE_PASSWORD: Cambiar contraseña de usuario autenticado
 * Usa service_role + user token para operar en contexto del usuario
 */
async function handleChangePassword(payload: AuthOperationPayload, req: Request): Promise<Response> {
  const authHeader = req.headers.get("Authorization");
  const token = authHeader?.replace("Bearer ", "");

  if (!token) {
    return jsonResponse({
      success: false,
      action: "change_password",
      error: "Authorization header required",
      error_code: "missing_token",
    } as AuthOperationResult, 401);
  }

  if (!payload.new_password) {
    return jsonResponse({
      success: false,
      action: "change_password",
      error: "new_password is required",
      error_code: "missing_new_password",
    } as AuthOperationResult, 400);
  }

  try {
    const supabase = getServiceClientWithUserToken(token);

    const { data, error } = await supabase.auth.updateUser({
      password: payload.new_password,
    });

    if (error) {
      return jsonResponse({
        success: false,
        action: "change_password",
        error: error.message,
        error_code: "password_change_failed",
      } as AuthOperationResult, 400);
    }

    return jsonResponse({
      success: true,
      action: "change_password",
      message: "Password changed successfully",
      user_id: data.user?.id,
    } as AuthOperationResult);

  } catch (error) {
    return jsonResponse({
      success: false,
      action: "change_password",
      error: error instanceof Error ? error.message : "Unknown error",
      error_code: "password_change_error",
    } as AuthOperationResult, 500);
  }
}

/**
 * RESET_PASSWORD: Iniciar proceso de reset de contraseña
 * Usa anon client (sin autenticación requerida)
 */
async function handleResetPassword(payload: AuthOperationPayload): Promise<Response> {
  if (!payload.email) {
    return jsonResponse({
      success: false,
      action: "reset_password",
      error: "email is required",
      error_code: "missing_email",
    } as AuthOperationResult, 400);
  }

  try {
    const supabase = getAnonClient();

    const { error } = await supabase.auth.resetPasswordForEmail(payload.email, {
      redirectTo: `${getSupabaseUrl()}/auth/v1/verify`,
    });

    if (error) {
      return jsonResponse({
        success: false,
        action: "reset_password",
        error: error.message,
        error_code: "reset_failed",
      } as AuthOperationResult, 400);
    }

    return jsonResponse({
      success: true,
      action: "reset_password",
      message: "Password reset email sent",
      email: payload.email,
    } as AuthOperationResult);

  } catch (error) {
    return jsonResponse({
      success: false,
      action: "reset_password",
      error: error instanceof Error ? error.message : "Unknown error",
      error_code: "reset_error",
    } as AuthOperationResult, 500);
  }
}

/**
 * RESEND_VERIFICATION: Reenviar email de verificación
 * Usa anon client (sin autenticación requerida)
 */
async function handleResendVerification(payload: AuthOperationPayload): Promise<Response> {
  if (!payload.email) {
    return jsonResponse({
      success: false,
      action: "resend_verification",
      error: "email is required",
      error_code: "missing_email",
    } as AuthOperationResult, 400);
  }

  try {
    const supabase = getAnonClient();

    const { error } = await supabase.auth.resend({
      type: "signup",
      email: payload.email,
    });

    if (error) {
      return jsonResponse({
        success: false,
        action: "resend_verification",
        error: error.message,
        error_code: "resend_failed",
      } as AuthOperationResult, 400);
    }

    return jsonResponse({
      success: true,
      action: "resend_verification",
      message: "Verification email resent",
      email: payload.email,
    } as AuthOperationResult);

  } catch (error) {
    return jsonResponse({
      success: false,
      action: "resend_verification",
      error: error instanceof Error ? error.message : "Unknown error",
      error_code: "resend_error",
    } as AuthOperationResult, 500);
  }
}
