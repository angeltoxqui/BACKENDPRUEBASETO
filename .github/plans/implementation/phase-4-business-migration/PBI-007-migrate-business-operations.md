# PBI-007: Migrate Business Operations

**Epic**: Phase 4 - Business Logic Migration  
**Priority**: High  
**Effort**: 3 días  
**Dependencies**: PBI-006  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Migrate core business operations (inventory, products, tables, orders) from FastAPI direct DB access to Edge Functions. Leverage existing `business-operations` Edge Function from supabase_copy/ and enhance with comprehensive business logic.

### **Migration Strategy**
1. **Copy & Enhance** - Use supabase_copy/functions/business-operations as base
2. **Unified Interface** - Single Edge Function handles multiple business domains  
3. **Gradual Migration** - Enable per-endpoint migration with feature flags
4. **Data Consistency** - Ensure business rules maintained in migration

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: Business Edge Function Enhanced**
- [ ] Inventory management operations complete
- [ ] Products/recipes operations complete  
- [ ] Tables management complete
- [ ] Orders processing complete

### **AC-2: Data Integrity Maintained**
- [ ] All business rules preserved
- [ ] Stock management accuracy maintained
- [ ] Order state transitions correct
- [ ] Audit trails preserved

### **AC-3: Performance & Reliability**
- [ ] Response times equal or better than direct DB
- [ ] Error handling comprehensive
- [ ] Transaction isolation maintained

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: Copy & Setup Business Edge Function (2 hours)**

```typescript
// supabase/functions/business-operations/index.ts
import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2.38.4'

interface RequestContext {
  method: string
  path: string
  query_params: Record<string, string>
  tenant_context: {
    tenant_id: number
    tenant_schema: string
    user_id: string
    user_role: string
  }
}

interface BusinessRequest {
  method: string
  path: string
  query_params: Record<string, any>
  tenant_context: any
  data?: any
}

serve(async (req) => {
  try {
    // Initialize Supabase client
    const supabaseClient = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
    )

    // Parse request
    const request: BusinessRequest = await req.json()
    const { method, path, tenant_context, data = {} } = request

    // Route to appropriate handler
    const response = await routeBusinessOperation(
      supabaseClient,
      method,
      path,
      tenant_context,
      data
    )

    return new Response(JSON.stringify(response), {
      headers: { 'Content-Type': 'application/json' },
      status: response.success ? 200 : 400
    })

  } catch (error) {
    console.error('Business operations error:', error)
    return new Response(JSON.stringify({
      success: false,
      error: {
        code: 500,
        message: error.message || 'Internal server error'
      }
    }), {
      headers: { 'Content-Type': 'application/json' },
      status: 500
    })
  }
})

async function routeBusinessOperation(
  supabase: any,
  method: string,
  path: string,
  tenantContext: any,
  data: any
) {
  const { tenant_id, tenant_schema, user_id, user_role } = tenantContext

  // Set search_path for tenant
  await supabase.rpc('set_search_path_for_session', {
    schema_name: tenant_schema
  })

  // Route based on path pattern
  if (path.includes('/ingredients')) {
    return await handleIngredients(supabase, method, path, tenantContext, data)
  } else if (path.includes('/products')) {
    return await handleProducts(supabase, method, path, tenantContext, data)
  } else if (path.includes('/tables')) {
    return await handleTables(supabase, method, path, tenantContext, data)
  } else if (path.includes('/orders')) {
    return await handleOrders(supabase, method, path, tenantContext, data)
  } else {
    throw new Error(`Unsupported business operation: ${path}`)
  }
}
```

### **Step 2: Ingredients Management (4 hours)**

```typescript
// supabase/functions/business-operations/ingredients.ts
interface Ingredient {
  id?: number
  nombre: string
  categoria: string
  unidad_medida: string
  stock_actual: number
  stock_minimo: number
  costo_unitario: number
  proveedor?: string
  fecha_vencimiento?: string
  ubicacion_almacen?: string
  created_at?: string
  updated_at?: string
  created_by?: string
  updated_by?: string
}

export async function handleIngredients(
  supabase: any,
  method: string,
  path: string,
  tenantContext: any,
  data: any
) {
  const { user_id } = tenantContext
  
  switch (method) {
    case 'GET':
      return await listIngredients(supabase, path)
    case 'POST':
      return await createIngredient(supabase, data, user_id)
    case 'PUT':
      return await updateIngredient(supabase, path, data, user_id)
    case 'DELETE':
      return await deleteIngredient(supabase, path, user_id)
    default:
      throw new Error(`Unsupported method: ${method}`)
  }
}

async function listIngredients(supabase: any, path: string) {
  // Parse query parameters for filtering/pagination
  const urlParams = new URL(path, 'http://localhost').searchParams
  const category = urlParams.get('category')
  const lowStock = urlParams.get('low_stock') === 'true'
  const search = urlParams.get('search')
  
  let query = supabase
    .from('insumos')
    .select(`
      id, nombre, categoria, unidad_medida,
      stock_actual, stock_minimo, costo_unitario,
      proveedor, fecha_vencimiento, ubicacion_almacen,
      created_at, updated_at
    `)
    .order('nombre')

  // Apply filters
  if (category) {
    query = query.eq('categoria', category)
  }
  
  if (lowStock) {
    query = query.lt('stock_actual', supabase.raw('stock_minimo'))
  }
  
  if (search) {
    query = query.ilike('nombre', `%${search}%`)
  }

  const { data: ingredients, error } = await query

  if (error) {
    throw new Error(`Failed to list ingredients: ${error.message}`)
  }

  // Add computed fields
  const enrichedIngredients = ingredients.map(ing => ({
    ...ing,
    is_low_stock: ing.stock_actual <= ing.stock_minimo,
    stock_value: ing.stock_actual * ing.costo_unitario,
    days_until_expiry: ing.fecha_vencimiento 
      ? Math.ceil((new Date(ing.fecha_vencimiento).getTime() - Date.now()) / (1000 * 60 * 60 * 24))
      : null
  }))

  return {
    success: true,
    data: enrichedIngredients,
    metadata: {
      total: ingredients.length,
      low_stock_count: enrichedIngredients.filter(i => i.is_low_stock).length
    }
  }
}

async function createIngredient(supabase: any, data: Ingredient, userId: string) {
  // Validate required fields
  const required = ['nombre', 'categoria', 'unidad_medida', 'stock_actual', 'costo_unitario']
  for (const field of required) {
    if (!data[field]) {
      throw new Error(`Missing required field: ${field}`)
    }
  }

  // Set audit fields
  const ingredientData = {
    ...data,
    created_by: userId,
    updated_by: userId,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  }

  const { data: ingredient, error } = await supabase
    .from('insumos')
    .insert(ingredientData)
    .select()
    .single()

  if (error) {
    throw new Error(`Failed to create ingredient: ${error.message}`)
  }

  // If initial stock > 0, create expense record
  if (ingredient.stock_actual > 0) {
    await createInitialStockExpense(supabase, ingredient, userId)
  }

  return {
    success: true,
    data: ingredient,
    message: 'Ingredient created successfully'
  }
}

async function updateIngredient(supabase: any, path: string, data: any, userId: string) {
  const ingredientId = extractIdFromPath(path)
  
  // Get current ingredient for stock comparison
  const { data: currentIngredient } = await supabase
    .from('insumos')
    .select('*')
    .eq('id', ingredientId)
    .single()

  if (!currentIngredient) {
    throw new Error('Ingredient not found')
  }

  // Update ingredient
  const updateData = {
    ...data,
    updated_by: userId,
    updated_at: new Date().toISOString()
  }

  const { data: updatedIngredient, error } = await supabase
    .from('insumos')
    .update(updateData)
    .eq('id', ingredientId)
    .select()
    .single()

  if (error) {
    throw new Error(`Failed to update ingredient: ${error.message}`)
  }

  // Handle stock increase (create expense)
  if (data.stock_actual && data.stock_actual > currentIngredient.stock_actual) {
    const stockIncrease = data.stock_actual - currentIngredient.stock_actual
    const totalCost = stockIncrease * (data.costo_unitario || currentIngredient.costo_unitario)
    
    await createStockExpense(supabase, updatedIngredient, stockIncrease, totalCost, userId)
  }

  return {
    success: true,
    data: updatedIngredient,
    message: 'Ingredient updated successfully'
  }
}

async function deleteIngredient(supabase: any, path: string, userId: string) {
  const ingredientId = extractIdFromPath(path)

  // Check if ingredient is used in any recipes
  const { data: recipeUsage } = await supabase
    .from('receta_insumo')
    .select('receta_id')
    .eq('insumo_id', ingredientId)
    .limit(1)

  if (recipeUsage && recipeUsage.length > 0) {
    throw new Error('Cannot delete ingredient: it is used in one or more recipes')
  }

  const { error } = await supabase
    .from('insumos')
    .delete()
    .eq('id', ingredientId)

  if (error) {
    throw new Error(`Failed to delete ingredient: ${error.message}`)
  }

  return {
    success: true,
    message: 'Ingredient deleted successfully'
  }
}

// Helper functions
async function createInitialStockExpense(supabase: any, ingredient: any, userId: string) {
  const totalCost = ingredient.stock_actual * ingredient.costo_unitario
  
  await supabase
    .from('expenses')
    .insert({
      categoria: 'inventory',
      descripcion: `Initial stock: ${ingredient.nombre}`,
      monto: totalCost,
      fecha: new Date().toISOString().split('T')[0],
      metodo_pago: 'cash',  // Default
      created_by: userId,
      updated_by: userId
    })
}

async function createStockExpense(
  supabase: any, 
  ingredient: any, 
  quantity: number, 
  cost: number, 
  userId: string
) {
  await supabase
    .from('expenses')
    .insert({
      categoria: 'inventory',
      descripcion: `Stock purchase: ${ingredient.nombre} (+${quantity} ${ingredient.unidad_medida})`,
      monto: cost,
      fecha: new Date().toISOString().split('T')[0],
      metodo_pago: 'cash',
      created_by: userId,
      updated_by: userId
    })
}

function extractIdFromPath(path: string): number {
  const matches = path.match(/\/(\d+)(?:\/|$)/)
  if (!matches) {
    throw new Error('Invalid path: no ID found')
  }
  return parseInt(matches[1])
}
```

### **Step 3: Products/Recipes Management (4 hours)**

```typescript
// supabase/functions/business-operations/products.ts
export async function handleProducts(
  supabase: any,
  method: string,
  path: string,
  tenantContext: any,
  data: any
) {
  const { user_id } = tenantContext
  
  switch (method) {
    case 'GET':
      return await listProducts(supabase, path)
    case 'POST':
      return await createProduct(supabase, data, user_id)
    case 'PUT':
      return await updateProduct(supabase, path, data, user_id)
    case 'DELETE':
      return await deleteProduct(supabase, path, user_id)
    default:
      throw new Error(`Unsupported method: ${method}`)
  }
}

async function listProducts(supabase: any, path: string) {
  const urlParams = new URL(path, 'http://localhost').searchParams
  const includeRecipe = urlParams.get('include_recipe') === 'true'
  const category = urlParams.get('category')
  const available = urlParams.get('available') === 'true'

  let query = supabase
    .from('productos')
    .select(`
      id, nombre, descripcion, categoria, precio, 
      disponible, tiempo_preparacion, imagen_url,
      created_at, updated_at
    `)
    .order('nombre')

  if (category) {
    query = query.eq('categoria', category)
  }
  
  if (available) {
    query = query.eq('disponible', true)
  }

  const { data: products, error } = await query

  if (error) {
    throw new Error(`Failed to list products: ${error.message}`)
  }

  // Include recipes if requested
  if (includeRecipe) {
    for (const product of products) {
      const { data: recipe } = await supabase
        .from('recetas')
        .select(`
          id, instrucciones, rendimiento,
          receta_insumo!inner(
            cantidad, unidad,
            insumos!inner(id, nombre, unidad_medida, stock_actual, costo_unitario)
          )
        `)
        .eq('producto_id', product.id)
        .single()

      if (recipe) {
        product.recipe = {
          id: recipe.id,
          instrucciones: recipe.instrucciones,
          rendimiento: recipe.rendimiento,
          ingredients: recipe.receta_insumo.map((ri: any) => ({
            id: ri.insumos.id,
            nombre: ri.insumos.nombre,
            cantidad: ri.cantidad,
            unidad: ri.unidad,
            unidad_medida: ri.insumos.unidad_medida,
            stock_actual: ri.insumos.stock_actual,
            costo_unitario: ri.insumos.costo_unitario,
            costo_total: ri.cantidad * ri.insumos.costo_unitario
          }))
        }

        // Calculate if product can be made (all ingredients available)
        product.can_make = recipe.receta_insumo.every((ri: any) => 
          ri.insumos.stock_actual >= ri.cantidad
        )

        // Calculate cost
        product.recipe.total_cost = recipe.receta_insumo.reduce(
          (sum: number, ri: any) => sum + (ri.cantidad * ri.insumos.costo_unitario), 
          0
        )
      }
    }
  }

  return {
    success: true,
    data: products,
    metadata: {
      total: products.length,
      available_count: products.filter((p: any) => p.disponible).length
    }
  }
}

async function createProduct(supabase: any, data: any, userId: string) {
  const { recipe, ...productData } = data

  // Validate required fields
  const required = ['nombre', 'categoria', 'precio']
  for (const field of required) {
    if (!productData[field]) {
      throw new Error(`Missing required field: ${field}`)
    }
  }

  // Start transaction
  const { data: product, error: productError } = await supabase
    .from('productos')
    .insert({
      ...productData,
      created_by: userId,
      updated_by: userId,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    })
    .select()
    .single()

  if (productError) {
    throw new Error(`Failed to create product: ${productError.message}`)
  }

  // Create recipe if provided
  if (recipe) {
    await createRecipe(supabase, product.id, recipe, userId)
  }

  return {
    success: true,
    data: product,
    message: 'Product created successfully'
  }
}

async function createRecipe(supabase: any, productId: number, recipe: any, userId: string) {
  const { ingredients, ...recipeData } = recipe

  // Create recipe
  const { data: newRecipe, error: recipeError } = await supabase
    .from('recetas')
    .insert({
      producto_id: productId,
      ...recipeData,
      created_by: userId,
      updated_by: userId
    })
    .select()
    .single()

  if (recipeError) {
    throw new Error(`Failed to create recipe: ${recipeError.message}`)
  }

  // Create recipe ingredients
  if (ingredients && ingredients.length > 0) {
    const recipeIngredients = ingredients.map((ing: any) => ({
      receta_id: newRecipe.id,
      insumo_id: ing.insumo_id,
      cantidad: ing.cantidad,
      unidad: ing.unidad
    }))

    const { error: ingredientsError } = await supabase
      .from('receta_insumo')
      .insert(recipeIngredients)

    if (ingredientsError) {
      throw new Error(`Failed to create recipe ingredients: ${ingredientsError.message}`)
    }
  }

  return newRecipe
}
```

### **Step 4: FastAPI Migration Flags (1 hour)**

```python
# backend/app/core/config.py - Add migration flags
class Settings(BaseSettings):
    # ... existing settings ...
    
    # Migration flags for gradual rollout
    MIGRATE_INVENTORY_TO_EDGE: bool = False
    MIGRATE_PRODUCTS_TO_EDGE: bool = False
    MIGRATE_TABLES_TO_EDGE: bool = False
    MIGRATE_ORDERS_TO_EDGE: bool = False
    
    # Gateway configuration
    ENABLE_GATEWAY: bool = True
    EDGE_FUNCTION_TIMEOUT: int = 30

# backend/app/core/middleware/gateway.py - Update routing logic
class GatewayRouter:
    def __init__(self):
        self.settings = get_settings()
        # ... existing code ...
    
    def determine_request_source(self, request: Request) -> Tuple[RequestSource, str]:
        """Determine how to handle request with migration flags"""
        path = request.url.path
        
        # Check migration flags
        if "/inventory" in path and self.settings.MIGRATE_INVENTORY_TO_EDGE:
            return RequestSource.EDGE_FUNCTION, "business-operations"
        elif "/products" in path and self.settings.MIGRATE_PRODUCTS_TO_EDGE:
            return RequestSource.EDGE_FUNCTION, "business-operations"
        elif "/tables" in path and self.settings.MIGRATE_TABLES_TO_EDGE:
            return RequestSource.EDGE_FUNCTION, "business-operations"
        elif "/orders" in path and self.settings.MIGRATE_ORDERS_TO_EDGE:
            return RequestSource.EDGE_FUNCTION, "business-operations"
        
        # Fall back to existing logic
        return self._original_determine_request_source(request)
```

---

## 🧪 **TESTING REQUIREMENTS**

### **Business Logic Tests**
```python
# backend/tests/business/test_business_migration.py
class TestBusinessMigration:
    async def test_ingredients_crud_edge_vs_direct(self):
        """Compare Edge Function vs direct DB results"""
        
    async def test_products_with_recipes_migration(self):
        """Test complex product+recipe operations"""
        
    async def test_stock_management_consistency(self):
        """Test stock updates maintain consistency"""
        
    async def test_migration_flag_switching(self):
        """Test gradual migration with feature flags"""
```

---

## ✅ **DEFINITION OF DONE**

### **Business Operations Migrated**
- [ ] Inventory operations in Edge Function
- [ ] Products/recipes operations in Edge Function
- [ ] Tables management in Edge Function
- [ ] Orders processing in Edge Function

### **Data Consistency Maintained**
- [ ] All business rules preserved
- [ ] Stock management accurate
- [ ] Order workflows correct

### **Migration Strategy Working**
- [ ] Feature flags enable gradual rollout
- [ ] Fallback mechanisms functional
- [ ] Performance meets requirements

---

**Status**: Ready for Implementation  
**Risk**: High (Business logic migration)