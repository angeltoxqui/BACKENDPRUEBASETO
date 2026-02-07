/**
 * Types para Auth Operations Edge Function
 */

/**
 * Acciones disponibles para auth-operations
 */
export type AuthAction =
  | "verify_token"
  | "refresh_token"
  | "change_password"
  | "reset_password"
  | "resend_verification";

/**
 * Payload base para auth-operations
 */
export interface AuthOperationPayload {
  action: AuthAction;
  access_token?: string;
  refresh_token?: string;
  email?: string;
  old_password?: string;
  new_password?: string;
  reset_token?: string;
}

/**
 * Resultado estandarizado de auth-operations
 */
export interface AuthOperationResult {
  success: boolean;
  action: string;
  message?: string;
  user_id?: string;
  email?: string;
  error?: string;
  error_code?: string;
  data?: Record<string, unknown>;
}
