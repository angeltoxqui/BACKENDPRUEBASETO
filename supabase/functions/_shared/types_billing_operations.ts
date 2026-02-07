/**
 * Types para Billing Operations Edge Function
 * Facturación electrónica colombiana (DIAN) vía Factus API
 */

/**
 * Acciones disponibles para billing-operations
 */
export type BillingAction =
  | "create_invoice"
  | "list_invoices"
  | "get_invoice"
  | "validate_invoice"
  | "create_credit_note"
  | "sync_ranges"
  | "list_ranges"
  | "get_config"
  | "update_config";

/**
 * Payload base para billing-operations
 */
export interface BillingOperationPayload {
  action: BillingAction;
  tenant_id: number;
  data?: Record<string, unknown>;
}

/**
 * Resultado estandarizado de billing-operations
 */
export interface BillingOperationResult {
  success: boolean;
  message?: string;
  data?: unknown;
  errors?: string[];
}

/**
 * Datos de factura para creación
 */
export interface CreateInvoiceData {
  billing_resolution_id: number;
  customer_name: string;
  customer_nit: string;
  customer_email?: string;
  items: InvoiceItem[];
  notes?: string;
}

/**
 * Item de factura
 */
export interface InvoiceItem {
  description: string;
  quantity: number;
  unit_price: number;
  tax_rate?: number;
}

/**
 * Datos de configuración de facturación
 */
export interface BillingConfigData {
  nit?: string;
  factus_email?: string;
  factus_client_id?: string;
  factus_client_secret?: string;
  billing_active?: boolean;
}
