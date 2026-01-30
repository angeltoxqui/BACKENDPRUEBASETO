// _shared/types.ts
// Interfaces compartidas para Edge Functions de tenant management

/**
 * Acciones disponibles para tenant-management
 */
export type TenantAction = "create" | "update" | "pause" | "resume";

/**
 * Payload base para todas las acciones
 */
export interface TenantActionPayload {
  action: TenantAction;
  tenant_id: number;
}

/**
 * Payload para crear tenant
 */
export interface CreateTenantPayload extends TenantActionPayload {
  action: "create";
  name: string;
  plan?: "basic" | "pro" | "enterprise";
  owner_user_id?: string;
  admin_name?: string;
  admin_email?: string;
}

/**
 * Payload para actualizar tenant
 */
export interface UpdateTenantPayload extends TenantActionPayload {
  action: "update";
  name?: string;
  plan?: "basic" | "pro" | "enterprise";
  meta?: Record<string, unknown>;
}

/**
 * Payload para pausar tenant
 */
export interface PauseTenantPayload extends TenantActionPayload {
  action: "pause";
  reason?: string;
}

/**
 * Payload para reanudar tenant
 */
export interface ResumeTenantPayload extends TenantActionPayload {
  action: "resume";
}

/**
 * Union type of todos los payloads posibles
 */
export type TenantManagementPayload =
  | CreateTenantPayload
  | UpdateTenantPayload
  | PauseTenantPayload
  | ResumeTenantPayload;

/**
 * Respuesta estándar de las operaciones
 */
export interface TenantOperationResult {
  success: boolean;
  action: TenantAction;
  tenant_id: number;
  schema_name?: string;
  data?: Record<string, unknown>;
  error?: string;
}

/**
 * Resultado del RPC create_store_tenant
 */
export interface CreateStoreTenantResult {
  tenant_id: number;
  schema_name: string;
  name: string;
  plan: string;
  created_at: string;
}

/**
 * Helper para crear respuestas JSON
 */
export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

/**
 * Helper para respuestas de error
 */
export function errorResponse(
  error: string,
  message?: string,
  status = 400
): Response {
  return jsonResponse({ error, message }, status);
}

// ============================================================================
// SUPERADMIN MANAGEMENT TYPES
// ============================================================================

/**
 * Acciones disponibles para superadmin-management
 */
export type SuperadminAction = "create" | "update" | "pause" | "resume";

/**
 * Payload base para todas las acciones de superadmin
 */
export interface SuperadminActionPayload {
  action: SuperadminAction;
  user_id: string; // UUID string
}

/**
 * Payload para crear superadmin
 */
export interface CreateSuperadminPayload extends SuperadminActionPayload {
  action: "create";
  email?: string;
}

/**
 * Payload para actualizar superadmin
 */
export interface UpdateSuperadminPayload extends SuperadminActionPayload {
  action: "update";
  email?: string;
  is_active?: boolean;
}

/**
 * Payload para pausar superadmin
 */
export interface PauseSuperadminPayload extends SuperadminActionPayload {
  action: "pause";
  reason?: string;
}

/**
 * Payload para reanudar superadmin
 */
export interface ResumeSuperadminPayload extends SuperadminActionPayload {
  action: "resume";
}

/**
 * Union type de todos los payloads de superadmin posibles
 */
export type SuperadminManagementPayload =
  | CreateSuperadminPayload
  | UpdateSuperadminPayload
  | PauseSuperadminPayload
  | ResumeSuperadminPayload;

/**
 * Respuesta estándar de las operaciones de superadmin
 */
export interface SuperadminOperationResult {
  success: boolean;
  action: SuperadminAction;
  user_id: string;
  data?: Record<string, unknown>;
  error?: string;
  error_code?: string;
  hint?: string;
}
