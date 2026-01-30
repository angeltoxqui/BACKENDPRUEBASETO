/**
 * Types para Tenant Management Edge Function
 */

/**
 * Acciones disponibles para tenant-management
 */
export type TenantAction = "create" | "update" | "pause" | "resume" | "list";

/**
 * Payload base para todas las acciones
 */
export interface TenantActionPayload {
  action: TenantAction;
  tenant_id?: number;
}

/**
 * Payload para crear tenant
 */
export interface CreateTenantPayload extends TenantActionPayload {
  action: "create";
  tenant_id: number;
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
  tenant_id: number;
  name?: string;
  plan?: "basic" | "pro" | "enterprise";
  meta?: Record<string, unknown>;
}

/**
 * Payload para pausar tenant
 */
export interface PauseTenantPayload extends TenantActionPayload {
  action: "pause";
  tenant_id: number;
  reason?: string;
}

/**
 * Payload para reanudar tenant
 */
export interface ResumeTenantPayload extends TenantActionPayload {
  action: "resume";
  tenant_id: number;
}

/**
 * Payload para listar tenants
 */
export interface ListTenantsPayload extends TenantActionPayload {
  action: "list";
  limit?: number;
  offset?: number;
  status?: "active" | "suspended" | "pending";
}

/**
 * Union type of todos los payloads posibles
 */
export type TenantManagementPayload =
  | CreateTenantPayload
  | UpdateTenantPayload
  | PauseTenantPayload
  | ResumeTenantPayload
  | ListTenantsPayload;

/**
 * Respuesta estándar de las operaciones
 */
export interface TenantOperationResult {
  success: boolean;
  action: TenantAction;
  tenant_id?: number;
  schema_name?: string;
  data?: Record<string, unknown>;
  error?: string;
  error_code?: string;
  hint?: string;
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