# PBI-002: Eliminate FastAPI Auth Endpoints 

## Epic  
Fase 1 - FastAPI Integration

## Resumen
Eliminar completamente los endpoints de autenticación propios del backend FastAPI y migrar frontend a usar Supabase Auth directamente, aprovechando la infraestructura ya implementada.

## Estado Base
- ✅ **Supabase Auth**: Completamente operativo con JWKS validation
- ✅ **RPCs Auth**: `auth_management` Edge Function implementada
- ❌ **FastAPI**: Aún expone `/auth/login`, `/auth/register` endpoints propios
- ❌ **Frontend**: Usa endpoints FastAPI en lugar de Supabase Auth directo

## Descripción Técnica
Según supabase-cli-improvement-plan.md, el enfoque es eliminar la duplicación de auth endpoints y usar Supabase Auth como única fuente de identidad, manteniendo solo JWT validation en FastAPI.

## User Stories
- **Como** usuario
- **Quiero** autenticarme directamente con Supabase
- **Para** tener una experiencia consistente y segura sin duplicación

## Acceptance Criteria
- [ ] **ELIMINAR** completamente: `backend/app/routers/public/auth.py`
- [ ] **ELIMINAR** endpoints: `/api/v1/auth/login`, `/api/v1/auth/register`, `/api/v1/auth/logout`
- [ ] **MANTENER** solo: `get_current_user()`, `get_current_superadmin()` dependencies
- [ ] Documentar migración frontend: FastAPI auth → Supabase Auth directo
- [ ] Update cookie management para solo manejar session tokens
- [ ] Tests verifican que auth endpoints retornan 404
- [ ] Frontend examples usando Supabase Auth directo

## Migration Strategy
### ANTES (FastAPI + Frontend)
```python
# FastAPI endpoint (ELIMINAR)
@router.post("/auth/login")
def login(credentials: LoginRequest):
    # Validation logic duplicated
    return {"access_token": jwt_token}
```

```javascript
// Frontend (CAMBIAR)
const response = await fetch('/api/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password })
});
```

### DESPUÉS (Solo Supabase Auth)
```python
# FastAPI - NO auth endpoints, solo dependencies
@router.get("/protected")
def protected_endpoint(user = Depends(get_current_user)):
    return {"user_id": user["sub"]}
```

```javascript  
// Frontend (NUEVO APPROACH)
const { data, error } = await supabase.auth.signInWithPassword({
    email: email,
    password: password
});

// JWT automáticamente manejado por Supabase client
const { data } = await supabase.auth.getUser();
```

## Files to Modify/Remove
- **REMOVE**: `backend/app/routers/public/auth.py` (completamente)
- **UPDATE**: `backend/app/routers/__init__.py` (remove auth router import)
- **UPDATE**: `backend/app/core/client/cookies_management.py` (simplify)
- **CREATE**: `docs/frontend-auth-migration.md` (migration guide)
- **UPDATE**: Tests to verify auth endpoints removed

## Integration with Existing Infrastructure
- ✅ **Keep**: JWKS validation in `get_current_user()` 
- ✅ **Keep**: Tenant resolution via middleware
- ✅ **Keep**: Edge Functions for business logic
- ❌ **Remove**: Duplicate auth logic in FastAPI

## Frontend Migration Guide to Create
```markdown
## Auth Migration: FastAPI → Supabase Direct

### Installation  
```bash
npm install @supabase/supabase-js
```

### Configuration
```javascript
import { createClient } from '@supabase/supabase-js'

const supabase = createClient(
    'your-supabase-url',
    'your-supabase-anon-key'  
)
```

### Login Flow
```javascript
// Replace FastAPI /auth/login calls
const { data, error } = await supabase.auth.signInWithPassword({
    email: 'user@example.com',
    password: 'password123'
})

if (data.user) {
    // JWT available in data.session.access_token
    // Automatically included in subsequent Supabase calls
}
```

### Protected FastAPI Calls
```javascript
// JWT automatically handled if using Supabase client
const response = await fetch('/api/v1/protected-endpoint', {
    headers: {
        'Authorization': `Bearer ${data.session.access_token}`
    }
});
```

## Dependencies
- Depends on: PBI-001 (Edge Function integration)
- Enables: Simplified auth flow, reduced maintenance
- Integrates with: existing JWKS validation

## Definition of Done
- [ ] All FastAPI auth endpoints removed and return 404
- [ ] Frontend can authenticate using only Supabase Auth
- [ ] Protected FastAPI endpoints still work with Supabase JWT
- [ ] Migration documentation complete with examples
- [ ] No duplicate auth logic between FastAPI and Supabase

## Priority: High  
## Effort: 5 story points
## Assignee: Backend Team