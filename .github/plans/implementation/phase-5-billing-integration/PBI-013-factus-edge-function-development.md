# PBI-013: Factus Edge Function Development

**Epic**: Phase 5 - Billing Integration  
**Priority**: Critical  
**Effort**: 1 día  
**Dependencies**: PBI-012  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Migrar el servicio de Factus del módulo supabase_copy/backend-facturacion a Edge Functions, adaptando la lógica al sistema auth-aware y multi-tenant. Mantener toda la funcionalidad de facturación electrónica DIAN/Factus mientras se integra con la arquitectura serverless.

### **Migration Strategy**
- **Preserve Functionality**: Toda la lógica de Factus se mantiene
- **Auth Integration**: Edge Function recibe contexto de tenant desde JWT
- **Database Integration**: Usar schema tenant centralizado en lugar de DB separada
- **Error Handling**: Mantener robustez para compliance DIAN

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: Factus Edge Function Operational**
- [ ] Edge Function billing-operations desplegada y funcional
- [ ] Factus client library integrada en Deno runtime
- [ ] Authentication con Factus API funcional
- [ ] CRUD operations para invoices/billing_resolutions

### **AC-2: Multi-Tenant Integration**
- [ ] Edge Function recibe tenant context desde JWT/headers
- [ ] Queries usan schema tenant apropiado
- [ ] Billing credentials leídos desde configuración tenant
- [ ] Aislamiento completo entre tenants

### **AC-3: Production Readiness**
- [ ] Error handling robusto para compliance DIAN
- [ ] Logging apropiado para debugging facturación
- [ ] Timeout configuration para llamadas Factus
- [ ] Retry logic para resilience

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: Edge Function Base Structure (2 hours)**

```typescript
// supabase/functions/billing-operations/index.ts
import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2.38.4'

interface BillingRequest {
  method: string
  path: string
  query_params: Record<string, any>
  tenant_context: {
    tenant_id: number
    tenant_schema: string
    user_id: string
    user_role: string
  }
  data?: any
}

interface BillingResponse {
  success: boolean
  data?: any
  error?: {
    code: number | string
    message: string
    details?: any
  }
  metadata?: {
    tenant_id: number
    operation: string
    timestamp: string
  }
}

serve(async (req) => {
  try {
    // Initialize Supabase client
    const supabaseClient = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
    )

    // Parse request
    const request: BillingRequest = await req.json()
    const { method, path, tenant_context, data = {} } = request

    // Validate tenant context
    if (!tenant_context?.tenant_id || !tenant_context?.tenant_schema) {
      throw new Error('Missing tenant context for billing operation')
    }

    // Set tenant context for RLS
    await supabaseClient.rpc('set_config', {
      setting_name: 'app.current_tenant_id',
      setting_value: tenant_context.tenant_id.toString(),
      is_local: true
    })

    // Route to appropriate handler
    const response = await routeBillingOperation(
      supabaseClient,
      method,
      path,
      tenant_context,
      data
    )

    return new Response(JSON.stringify(response), {
      headers: { 'Content-Type': 'application/json' },
      status: response.success ? 200 : (response.error?.code === 'VALIDATION_ERROR' ? 400 : 500)
    })

  } catch (error) {
    console.error('Billing operations error:', error)
    
    const errorResponse: BillingResponse = {
      success: false,
      error: {
        code: 'INTERNAL_ERROR',
        message: error.message || 'Internal billing service error',
        details: process.env.NODE_ENV === 'development' ? error.stack : undefined
      }
    }

    return new Response(JSON.stringify(errorResponse), {
      headers: { 'Content-Type': 'application/json' },
      status: 500
    })
  }
})

async function routeBillingOperation(
  supabase: any,
  method: string,
  path: string,
  tenantContext: any,
  data: any
): Promise<BillingResponse> {
  
  // Route based on path pattern
  if (path.includes('/billing-resolutions')) {
    return await handleBillingResolutions(supabase, method, path, tenantContext, data)
  } else if (path.includes('/invoices')) {
    return await handleInvoices(supabase, method, path, tenantContext, data)
  } else if (path.includes('/emit-invoice')) {
    return await handleInvoiceEmission(supabase, method, path, tenantContext, data)
  } else if (path.includes('/sync-resolutions')) {
    return await handleResolutionSync(supabase, method, path, tenantContext, data)
  } else {
    throw new Error(`Unsupported billing operation: ${path}`)
  }
}
```

### **Step 2: Factus Client Integration (3 hours)**

```typescript
// supabase/functions/billing-operations/factus-client.ts
interface FactusCredentials {
  client_id: string
  client_secret: string
  email: string
  password: string
}

interface FactusConfig {
  base_url: string
  timeout: number
  retry_attempts: number
}

class FactusClient {
  private credentials: FactusCredentials
  private config: FactusConfig
  private accessToken?: string
  private tokenExpiry?: Date

  constructor(credentials: FactusCredentials) {
    this.credentials = credentials
    this.config = {
      base_url: Deno.env.get('FACTUS_BASE_URL') ?? 'https://api.factus.com.co',
      timeout: 30000, // 30 seconds
      retry_attempts: 3
    }
  }

  async authenticate(): Promise<void> {
    // Check if current token is still valid
    if (this.accessToken && this.tokenExpiry && new Date() < this.tokenExpiry) {
      return
    }

    try {
      const response = await fetch(`${this.config.base_url}/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          client_id: this.credentials.client_id,
          client_secret: this.credentials.client_secret,
          email: this.credentials.email,
          password: this.credentials.password,
        }),
      })

      if (!response.ok) {
        throw new Error(`Factus authentication failed: ${response.statusText}`)
      }

      const authData = await response.json()
      this.accessToken = authData.access_token
      // Assume token expires in 1 hour if not specified
      this.tokenExpiry = new Date(Date.now() + (authData.expires_in || 3600) * 1000)
      
    } catch (error) {
      console.error('Factus authentication error:', error)
      throw new Error(`Failed to authenticate with Factus: ${error.message}`)
    }
  }

  async createInvoice(invoiceData: any): Promise<any> {
    await this.authenticate()

    const payload = this.transformInvoiceData(invoiceData)

    try {
      const response = await this.makeRequest('POST', '/invoices', payload)
      return response
    } catch (error) {
      console.error('Invoice creation error:', error)
      throw new Error(`Failed to create invoice: ${error.message}`)
    }
  }

  async getNumberingRanges(): Promise<any[]> {
    await this.authenticate()

    try {
      const response = await this.makeRequest('GET', '/numbering-ranges')
      return response.data || []
    } catch (error) {
      console.error('Numbering ranges fetch error:', error)
      throw new Error(`Failed to fetch numbering ranges: ${error.message}`)
    }
  }

  private async makeRequest(method: string, endpoint: string, data?: any): Promise<any> {
    const url = `${this.config.base_url}${endpoint}`
    const options: RequestInit = {
      method,
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${this.accessToken}`,
      },
    }

    if (data && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
      options.body = JSON.stringify(data)
    }

    let lastError: Error
    
    // Retry logic
    for (let attempt = 1; attempt <= this.config.retry_attempts; attempt++) {
      try {
        const controller = new AbortController()
        const timeoutId = setTimeout(() => controller.abort(), this.config.timeout)
        
        options.signal = controller.signal

        const response = await fetch(url, options)
        clearTimeout(timeoutId)

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`)
        }

        return await response.json()

      } catch (error) {
        lastError = error
        console.warn(`Factus API attempt ${attempt} failed:`, error.message)
        
        if (attempt === this.config.retry_attempts) {
          break
        }
        
        // Wait before retry (exponential backoff)
        await new Promise(resolve => setTimeout(resolve, Math.pow(2, attempt) * 1000))
      }
    }

    throw lastError
  }

  private transformInvoiceData(invoiceData: any): any {
    // Transform from our internal format to Factus format
    return {
      customer: {
        identification: {
          type: 'nit',
          number: invoiceData.client.nit,
        },
        name: invoiceData.client.name,
        email: invoiceData.client.email,
        phone: invoiceData.client.phone,
      },
      items: invoiceData.items.map((item: any) => ({
        code: item.id,
        description: item.name,
        quantity: item.quantity,
        unit_price: item.price,
        total: item.price * item.quantity,
      })),
      payment: {
        method: invoiceData.paymentMethod,
        total: invoiceData.total,
      },
      notes: `Order Reference: ${invoiceData.orderId}`,
    }
  }
}

// Factory function to create Factus client with tenant credentials
async function createFactusClient(supabase: any, tenantId: number): Promise<FactusClient> {
  // Get Factus credentials from tenant configuration
  const { data: tenant, error } = await supabase
    .from('tenants')
    .select('factus_client_id, factus_client_secret, factus_email, factus_password')
    .eq('tenant_id', tenantId)
    .single()

  if (error || !tenant) {
    throw new Error(`Tenant ${tenantId} not found or Factus not configured`)
  }

  if (!tenant.factus_client_id || !tenant.factus_client_secret) {
    throw new Error(`Factus credentials not configured for tenant ${tenantId}`)
  }

  return new FactusClient({
    client_id: tenant.factus_client_id,
    client_secret: tenant.factus_client_secret,
    email: tenant.factus_email,
    password: tenant.factus_password,
  })
}
```

### **Step 3: Invoice Operations (3 hours)**

```typescript
// supabase/functions/billing-operations/invoice-operations.ts
async function handleInvoiceEmission(
  supabase: any,
  method: string,
  path: string,
  tenantContext: any,
  data: any
): Promise<BillingResponse> {
  
  if (method !== 'POST') {
    throw new Error('Invoice emission only supports POST method')
  }

  const { tenant_id, user_id } = tenantContext
  const { orderId, total, paymentMethod, client, items } = data

  try {
    // 1. Validate required data
    if (!orderId || !total || !client || !items?.length) {
      return {
        success: false,
        error: {
          code: 'VALIDATION_ERROR',
          message: 'Missing required invoice data: orderId, total, client, items'
        }
      }
    }

    // 2. Get active billing resolution
    const { data: resolution, error: resolutionError } = await supabase
      .from('billing_resolutions')
      .select('*')
      .eq('is_active', true)
      .eq('is_expired', false)
      .lt('current_number', 'number_to')
      .gt('expiration_date', new Date().toISOString().split('T')[0])
      .single()

    if (resolutionError || !resolution) {
      return {
        success: false,
        error: {
          code: 'NO_RESOLUTION',
          message: 'No active billing resolution available. Please sync with DIAN.'
        }
      }
    }

    // 3. Generate invoice number
    const nextNumber = await supabase.rpc('increment_invoice_number', {
      p_resolution_id: resolution.id
    })

    const invoiceNumber = `${resolution.prefix}${String(nextNumber).padStart(6, '0')}`

    // 4. Create invoice record in database
    const { data: invoice, error: invoiceError } = await supabase
      .from('invoices')
      .insert({
        number: invoiceNumber,
        order_reference: orderId,
        total: total,
        status: 'CREATED',
        document_type: 'INVOICE',
        created_by: user_id,
        updated_by: user_id,
      })
      .select()
      .single()

    if (invoiceError) {
      throw new Error(`Failed to create invoice record: ${invoiceError.message}`)
    }

    // 5. Send to Factus for validation
    const factusClient = await createFactusClient(supabase, tenant_id)
    
    const factusInvoiceData = {
      orderId,
      total,
      paymentMethod,
      client,
      items,
      invoiceNumber,
    }

    const factusResponse = await factusClient.createInvoice(factusInvoiceData)

    // 6. Update invoice with Factus response
    const { error: updateError } = await supabase
      .from('invoices')
      .update({
        cufe: factusResponse.cufe,
        factus_id: factusResponse.id,
        status: 'VALIDATED',
        validated_at: new Date().toISOString(),
        pdf_url: factusResponse.pdf_url,
        xml_url: factusResponse.xml_url,
        qr_url: factusResponse.qr_url,
        api_response: factusResponse,
        updated_by: user_id,
      })
      .eq('id', invoice.id)

    if (updateError) {
      console.error('Failed to update invoice with Factus response:', updateError)
      // Don't fail the operation, but log the error
    }

    return {
      success: true,
      data: {
        invoice_id: invoice.id,
        invoice_number: invoiceNumber,
        cufe: factusResponse.cufe,
        status: 'VALIDATED',
        pdf_url: factusResponse.pdf_url,
        xml_url: factusResponse.xml_url,
        qr_url: factusResponse.qr_url,
      },
      metadata: {
        tenant_id,
        operation: 'emit_invoice',
        timestamp: new Date().toISOString(),
      }
    }

  } catch (error) {
    // Update invoice status to ERROR if it was created
    if (data.invoice_id) {
      await supabase
        .from('invoices')
        .update({
          status: 'ERROR',
          api_response: { error: error.message },
          updated_by: user_id,
        })
        .eq('id', data.invoice_id)
    }

    console.error('Invoice emission error:', error)
    
    return {
      success: false,
      error: {
        code: 'EMISSION_FAILED',
        message: error.message,
        details: process.env.NODE_ENV === 'development' ? error.stack : undefined
      },
      metadata: {
        tenant_id,
        operation: 'emit_invoice',
        timestamp: new Date().toISOString(),
      }
    }
  }
}

async function handleBillingResolutions(
  supabase: any,
  method: string,
  path: string,
  tenantContext: any,
  data: any
): Promise<BillingResponse> {
  
  const { tenant_id } = tenantContext

  switch (method) {
    case 'GET':
      // List billing resolutions
      const { data: resolutions, error } = await supabase
        .from('billing_resolutions')
        .select('*')
        .order('created_at', { ascending: false })

      if (error) {
        throw new Error(`Failed to fetch billing resolutions: ${error.message}`)
      }

      return {
        success: true,
        data: resolutions.map(r => ({
          ...r,
          remaining_numbers: Math.max(0, r.number_to - r.current_number),
          usage_percentage: ((r.current_number - r.number_from) / (r.number_to - r.number_from)) * 100,
          is_valid: r.is_active && !r.is_expired && r.current_number < r.number_to,
        })),
        metadata: {
          tenant_id,
          operation: 'list_resolutions',
          timestamp: new Date().toISOString(),
        }
      }

    case 'POST':
      // Sync resolutions from Factus
      return await handleResolutionSync(supabase, method, path, tenantContext, data)

    default:
      throw new Error(`Unsupported method ${method} for billing resolutions`)
  }
}

async function handleResolutionSync(
  supabase: any,
  method: string,
  path: string,
  tenantContext: any,
  data: any
): Promise<BillingResponse> {
  
  const { tenant_id, user_id } = tenantContext

  try {
    // Get numbering ranges from Factus
    const factusClient = await createFactusClient(supabase, tenant_id)
    const factusRanges = await factusClient.getNumberingRanges()

    const syncResults = []

    for (const range of factusRanges) {
      // Check if resolution already exists
      const { data: existingResolution } = await supabase
        .from('billing_resolutions')
        .select('id, current_number')
        .eq('factus_id', range.id)
        .single()

      if (existingResolution) {
        // Update existing resolution
        const { error: updateError } = await supabase
          .from('billing_resolutions')
          .update({
            resolution_number: range.resolution_number,
            prefix: range.prefix,
            number_from: range.number_from,
            number_to: range.number_to,
            resolution_date: range.resolution_date,
            expiration_date: range.expiration_date,
            technical_key: range.technical_key,
            is_active: range.is_active,
            is_expired: new Date(range.expiration_date) < new Date(),
            last_synced_at: new Date().toISOString(),
            updated_by: user_id,
          })
          .eq('id', existingResolution.id)

        if (updateError) {
          console.error(`Failed to update resolution ${range.id}:`, updateError)
        } else {
          syncResults.push({ factus_id: range.id, action: 'updated' })
        }

      } else {
        // Create new resolution
        const { error: insertError } = await supabase
          .from('billing_resolutions')
          .insert({
            factus_id: range.id,
            resolution_number: range.resolution_number,
            prefix: range.prefix,
            number_from: range.number_from,
            number_to: range.number_to,
            current_number: range.number_from, // Start at the beginning
            resolution_date: range.resolution_date,
            expiration_date: range.expiration_date,
            technical_key: range.technical_key,
            is_active: range.is_active,
            is_expired: new Date(range.expiration_date) < new Date(),
            last_synced_at: new Date().toISOString(),
            created_by: user_id,
            updated_by: user_id,
          })

        if (insertError) {
          console.error(`Failed to create resolution ${range.id}:`, insertError)
        } else {
          syncResults.push({ factus_id: range.id, action: 'created' })
        }
      }
    }

    return {
      success: true,
      data: {
        synced_resolutions: syncResults.length,
        sync_results: syncResults,
      },
      metadata: {
        tenant_id,
        operation: 'sync_resolutions',
        timestamp: new Date().toISOString(),
      }
    }

  } catch (error) {
    console.error('Resolution sync error:', error)
    
    return {
      success: false,
      error: {
        code: 'SYNC_FAILED',
        message: `Failed to sync billing resolutions: ${error.message}`,
      },
      metadata: {
        tenant_id,
        operation: 'sync_resolutions', 
        timestamp: new Date().toISOString(),
      }
    }
  }
}
```

---

## 🧪 **TESTING REQUIREMENTS**

### **Edge Function Tests**
```python
# backend/tests/billing/test_factus_edge_function.py
class TestFactusEdgeFunction:
    async def test_invoice_emission_end_to_end(self):
        """Test complete invoice emission flow"""
        
    async def test_billing_resolution_sync(self):
        """Test sync of billing resolutions from Factus"""
        
    async def test_tenant_isolation(self):
        """Test billing data isolation between tenants"""
        
    async def test_factus_client_authentication(self):
        """Test Factus client authentication"""
        
    async def test_error_handling_and_recovery(self):
        """Test error scenarios and recovery"""
```

---

## ✅ **DEFINITION OF DONE**

### **Edge Function Operational**
- [ ] billing-operations Edge Function deployed and working
- [ ] Factus client library integrated and authenticated
- [ ] Invoice emission flow complete end-to-end
- [ ] Billing resolution sync functional

### **Integration Complete**
- [ ] Multi-tenant context working correctly
- [ ] Database operations use tenant schema
- [ ] Error handling robust for production

### **Ready for Next PBI**
- [ ] Factus service ready for router integration
- [ ] All billing operations accessible via Edge Function
- [ ] Ready for PBI-014 (Router Integration)

---

**Status**: Ready for Implementation  
**Risk**: Medium (Complex integration)