# PBI-005: JWT Handling & Claims Management

**Epic**: Phase 2 - Supabase Auth Integration  
**Priority**: High  
**Effort**: 1 día  
**Dependencies**: PBI-004  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Implement comprehensive JWT handling con custom claims para tenant context, automatic refresh tokens, claims validation, y secure token management. Optimize JWT processing para minimal latency y maximum security.

### **JWT Strategy**
1. **Custom Claims** - tenant_id, role, permissions en JWT payload
2. **Refresh Handling** - Automatic token refresh sin interruption
3. **Claims Validation** - Strict validation de tenant access y permissions
4. **Token Security** - Secure storage, transmission, y invalidation

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: Custom Claims Implementation**
- [ ] JWT incluye tenant_id en custom claims
- [ ] Role-based permissions en claims
- [ ] Claims validation en cada request
- [ ] Claims update cuando cambia tenant access

### **AC-2: Token Refresh Management**
- [ ] Automatic refresh token handling
- [ ] Seamless token renewal
- [ ] Refresh failure handling
- [ ] Token expiry warnings

### **AC-3: Security & Performance**
- [ ] JWT validation optimized (<10ms)
- [ ] Secure token storage practices
- [ ] Token invalidation capability
- [ ] Claims tampering detection

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: Custom Claims Structure (2 hours)**

```python
# backend/app/core/jwt_claims.py
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, validator
from datetime import datetime
from enum import Enum

class TenantRole(str, Enum):
    """Standard tenant roles"""
    OWNER = "owner"
    ADMIN = "admin"  
    EMPLOYEE = "employee"
    READONLY = "readonly"

class TenantPermissions(str, Enum):
    """Granular permissions"""
    # Inventory management
    INVENTORY_READ = "inventory:read"
    INVENTORY_WRITE = "inventory:write"
    INVENTORY_DELETE = "inventory:delete"
    
    # Products management
    PRODUCTS_READ = "products:read"
    PRODUCTS_WRITE = "products:write"
    PRODUCTS_DELETE = "products:delete"
    
    # Orders management
    ORDERS_READ = "orders:read"
    ORDERS_WRITE = "orders:write"
    ORDERS_COMPLETE = "orders:complete"
    
    # Reports access
    REPORTS_SALES = "reports:sales"
    REPORTS_INVENTORY = "reports:inventory"
    REPORTS_FINANCIAL = "reports:financial"
    
    # Admin functions
    ADMIN_USERS = "admin:users"
    ADMIN_SETTINGS = "admin:settings"
    ADMIN_BILLING = "admin:billing"

class JWTClaims(BaseModel):
    """JWT Claims structure"""
    # Standard claims
    sub: str  # user_id (UUID)
    email: str
    exp: int  # expiry timestamp
    iat: int  # issued at
    aud: str  # audience
    
    # Supabase standard
    role: str = "authenticated"
    session_id: Optional[str] = None
    
    # Custom tenant claims
    tenant_id: Optional[int] = None
    tenant_role: Optional[TenantRole] = None
    tenant_permissions: List[TenantPermissions] = []
    tenant_schema: Optional[str] = None
    
    # Additional context
    app_metadata: Dict[str, Any] = {}
    user_metadata: Dict[str, Any] = {}
    
    @validator('tenant_schema', pre=True, always=True)
    def generate_tenant_schema(cls, v, values):
        """Auto-generate tenant_schema from tenant_id"""
        tenant_id = values.get('tenant_id')
        if tenant_id and not v:
            return f"tenant_{tenant_id:06d}"
        return v
    
    @validator('tenant_permissions', pre=True)
    def parse_permissions(cls, v):
        """Parse permissions from string or list"""
        if isinstance(v, str):
            return v.split(',') if v else []
        return v or []
    
    def has_permission(self, permission: TenantPermissions) -> bool:
        """Check if user has specific permission"""
        return permission in self.tenant_permissions
    
    def has_role(self, min_role: TenantRole) -> bool:
        """Check if user has minimum role level"""
        role_hierarchy = {
            TenantRole.READONLY: 1,
            TenantRole.EMPLOYEE: 2, 
            TenantRole.ADMIN: 3,
            TenantRole.OWNER: 4
        }
        
        user_level = role_hierarchy.get(self.tenant_role, 0)
        min_level = role_hierarchy.get(min_role, 999)
        
        return user_level >= min_level

class ClaimsBuilder:
    """Helper to build JWT claims"""
    
    @staticmethod
    def for_tenant_user(
        user_id: str,
        email: str, 
        tenant_id: int,
        role: TenantRole,
        permissions: List[TenantPermissions] = None
    ) -> Dict[str, Any]:
        """Build claims for tenant user"""
        
        # Default permissions based on role
        if permissions is None:
            permissions = ClaimsBuilder._default_permissions_for_role(role)
        
        return {
            "sub": user_id,
            "email": email,
            "tenant_id": tenant_id,
            "tenant_role": role.value,
            "tenant_permissions": [p.value for p in permissions],
            "tenant_schema": f"tenant_{tenant_id:06d}",
            "app_metadata": {
                "provider": "supabase",
                "providers": ["supabase"]
            }
        }
    
    @staticmethod
    def _default_permissions_for_role(role: TenantRole) -> List[TenantPermissions]:
        """Default permissions by role"""
        base_permissions = [
            TenantPermissions.INVENTORY_READ,
            TenantPermissions.PRODUCTS_READ,
            TenantPermissions.ORDERS_READ
        ]
        
        if role in [TenantRole.EMPLOYEE, TenantRole.ADMIN, TenantRole.OWNER]:
            base_permissions.extend([
                TenantPermissions.ORDERS_WRITE,
                TenantPermissions.ORDERS_COMPLETE
            ])
        
        if role in [TenantRole.ADMIN, TenantRole.OWNER]:
            base_permissions.extend([
                TenantPermissions.INVENTORY_WRITE,
                TenantPermissions.PRODUCTS_WRITE,
                TenantPermissions.REPORTS_SALES,
                TenantPermissions.REPORTS_INVENTORY
            ])
        
        if role == TenantRole.OWNER:
            base_permissions.extend([
                TenantPermissions.INVENTORY_DELETE,
                TenantPermissions.PRODUCTS_DELETE,
                TenantPermissions.REPORTS_FINANCIAL,
                TenantPermissions.ADMIN_USERS,
                TenantPermissions.ADMIN_SETTINGS,
                TenantPermissions.ADMIN_BILLING
            ])
        
        return base_permissions
```

### **Step 2: Enhanced JWT Validation (3 hours)**

```python
# backend/app/core/jwt_validator.py
import jwt
import httpx
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
from fastapi import HTTPException
from backend.app.core.jwt_claims import JWTClaims
from backend.app.core.config import get_settings
import asyncio
from functools import lru_cache
import logging

logger = logging.getLogger(__name__)

class JWTValidator:
    def __init__(self):
        self.settings = get_settings()
        self.jwk_client = None
        self._jwks_cache = None
        self._cache_expiry = None
        self._initialize_jwk_client()
    
    def _initialize_jwk_client(self):
        """Initialize JWK client with caching"""
        try:
            from jwt import PyJWKClient
            self.jwk_client = PyJWKClient(
                uri=f"{self.settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json",
                cache_keys=True,
                max_cached_keys=16,
                cache_jwks_by_jku=False
            )
        except Exception as e:
            logger.error(f"Failed to initialize JWK client: {e}")
            raise
    
    async def validate_and_parse_token(self, token: str) -> JWTClaims:
        """Validate JWT and return parsed claims"""
        try:
            # Get signing key
            signing_key = self.jwk_client.get_signing_key_from_jwt(token)
            
            # Decode token with validation
            raw_payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience="authenticated",
                issuer=f"{self.settings.SUPABASE_URL}/auth/v1",
                options={
                    "verify_exp": True,
                    "verify_aud": True,
                    "verify_iss": True,
                    "require": ["sub", "email", "exp", "iat"]
                }
            )
            
            # Parse into structured claims
            claims = JWTClaims(**raw_payload)
            
            # Additional validation
            await self._validate_claims(claims)
            
            return claims
            
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidAudienceError:
            raise HTTPException(status_code=401, detail="Invalid token audience")
        except jwt.InvalidIssuerError:
            raise HTTPException(status_code=401, detail="Invalid token issuer")
        except jwt.InvalidTokenError as e:
            raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
        except ValueError as e:
            raise HTTPException(status_code=401, detail=f"Invalid claims: {str(e)}")
    
    async def _validate_claims(self, claims: JWTClaims):
        """Additional business logic validation"""
        
        # Validate token is not too old (even if not expired)
        issued_at = datetime.fromtimestamp(claims.iat)
        max_age = timedelta(hours=24)  # Max token age
        if datetime.utcnow() - issued_at > max_age:
            raise HTTPException(status_code=401, detail="Token too old, please refresh")
        
        # Validate tenant access if tenant_id present
        if claims.tenant_id:
            await self._validate_tenant_access(claims.sub, claims.tenant_id)
    
    async def _validate_tenant_access(self, user_id: str, tenant_id: int):
        """Validate user has access to tenant"""
        from backend.app.core.database import get_master_db
        from sqlalchemy import text
        
        async with get_master_db() as db:
            result = await db.execute(
                text("""
                    SELECT 1 FROM public.tenant_users 
                    WHERE auth_user_id = :user_id AND tenant_id = :tenant_id
                    UNION
                    SELECT 1 FROM public.tenants 
                    WHERE tenant_id = :tenant_id AND status = 'active'
                """),
                {"user_id": user_id, "tenant_id": tenant_id}
            )
            
            if not result.first():
                raise HTTPException(
                    status_code=403, 
                    detail="No access to tenant or tenant inactive"
                )
    
    def extract_token_from_header(self, authorization: Optional[str]) -> str:
        """Extract token from Authorization header"""
        if not authorization:
            raise HTTPException(status_code=401, detail="Authorization header required")
        
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Bearer token required")
        
        return authorization[7:]  # Remove "Bearer "

class TokenRefreshManager:
    """Handle token refresh logic"""
    
    def __init__(self):
        self.settings = get_settings()
    
    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token using refresh token"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.settings.SUPABASE_URL}/auth/v1/token",
                json={
                    "refresh_token": refresh_token
                },
                headers={
                    "apikey": self.settings.SUPABASE_ANON_KEY,
                    "Content-Type": "application/json"
                }
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=401, 
                    detail="Token refresh failed"
                )
    
    def should_refresh_token(self, claims: JWTClaims) -> bool:
        """Check if token should be refreshed"""
        exp_time = datetime.fromtimestamp(claims.exp)
        refresh_threshold = timedelta(minutes=15)  # Refresh if <15min left
        
        return datetime.utcnow() + refresh_threshold > exp_time
    
    async def handle_token_refresh_if_needed(
        self, 
        claims: JWTClaims, 
        refresh_token: Optional[str] = None
    ) -> Tuple[JWTClaims, Optional[Dict[str, Any]]]:
        """Auto-refresh token if needed"""
        
        if self.should_refresh_token(claims) and refresh_token:
            try:
                new_tokens = await self.refresh_token(refresh_token)
                # Re-validate new access token
                validator = JWTValidator()
                new_claims = await validator.validate_and_parse_token(
                    new_tokens["access_token"]
                )
                return new_claims, new_tokens
                
            except HTTPException:
                # Refresh failed, continue with original token
                logger.warning(f"Token refresh failed for user {claims.sub}")
                pass
        
        return claims, None
```

### **Step 3: Permissions & Authorization (2 hours)**

```python
# backend/app/core/permissions.py
from functools import wraps
from fastapi import HTTPException, Depends
from backend.app.core.jwt_claims import JWTClaims, TenantRole, TenantPermissions
from backend.app.core.jwt_validator import JWTValidator
from typing import List, Union, Callable, Any

def require_permissions(
    *required_permissions: TenantPermissions
) -> Callable:
    """Decorator to require specific permissions"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract claims from dependencies
            claims = kwargs.get('current_user')
            if not isinstance(claims, JWTClaims):
                raise HTTPException(status_code=401, detail="Invalid authentication")
            
            # Check permissions
            missing_permissions = [
                p for p in required_permissions 
                if not claims.has_permission(p)
            ]
            
            if missing_permissions:
                raise HTTPException(
                    status_code=403, 
                    detail=f"Missing permissions: {[p.value for p in missing_permissions]}"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def require_role(min_role: TenantRole) -> Callable:
    """Decorator to require minimum role level"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            claims = kwargs.get('current_user')
            if not isinstance(claims, JWTClaims):
                raise HTTPException(status_code=401, detail="Invalid authentication")
            
            if not claims.has_role(min_role):
                raise HTTPException(
                    status_code=403,
                    detail=f"Requires {min_role.value} role or higher"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator

# FastAPI Dependencies
async def get_current_user_claims(
    authorization: str = Depends(lambda request: request.headers.get("authorization")),
    validator: JWTValidator = Depends(JWTValidator)
) -> JWTClaims:
    """Extract and validate current user claims"""
    token = validator.extract_token_from_header(authorization)
    claims = await validator.validate_and_parse_token(token)
    return claims

async def require_authenticated(
    claims: JWTClaims = Depends(get_current_user_claims)
) -> JWTClaims:
    """Ensure user is authenticated"""
    return claims

async def require_tenant_access(
    claims: JWTClaims = Depends(get_current_user_claims)
) -> JWTClaims:
    """Ensure user has tenant access"""
    if not claims.tenant_id:
        raise HTTPException(status_code=403, detail="Tenant access required")
    return claims

async def require_admin_access(
    claims: JWTClaims = Depends(require_tenant_access)
) -> JWTClaims:
    """Ensure user has admin access"""
    if not claims.has_role(TenantRole.ADMIN):
        raise HTTPException(status_code=403, detail="Admin access required")
    return claims
```

### **Step 4: Router Integration (1 hour)**

```python
# Example router update: backend/app/routers/inventory.py
from fastapi import APIRouter, Depends, HTTPException
from backend.app.core.permissions import (
    require_tenant_access,
    require_permissions,
    require_role
)
from backend.app.core.jwt_claims import JWTClaims, TenantPermissions, TenantRole

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])

@router.get("/ingredients")
@require_permissions(TenantPermissions.INVENTORY_READ)
async def list_ingredients(
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """List ingredients - requires inventory read permission"""
    # Use current_user.tenant_schema for DB queries
    pass

@router.post("/ingredients")
@require_permissions(TenantPermissions.INVENTORY_WRITE)
async def create_ingredient(
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """Create ingredient - requires inventory write permission"""
    pass

@router.delete("/ingredients/{ingredient_id}")
@require_permissions(TenantPermissions.INVENTORY_DELETE)
async def delete_ingredient(
    ingredient_id: int,
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """Delete ingredient - requires inventory delete permission"""
    pass

@router.post("/bulk-update")
@require_role(TenantRole.ADMIN)
async def bulk_update_inventory(
    current_user: JWTClaims = Depends(require_tenant_access)
):
    """Bulk update - requires admin role"""
    pass
```

---

## 🧪 **TESTING REQUIREMENTS**

### **JWT Claims Tests**
```python
# backend/tests/auth/test_jwt_claims.py
class TestJWTClaims:
    def test_claims_validation(self):
        """Test claims structure validation"""
        
    def test_permissions_checking(self):
        """Test permission validation logic"""
        
    def test_role_hierarchy(self):
        """Test role-based access control"""

    def test_tenant_schema_generation(self):
        """Test auto-generation of tenant_schema"""
```

---

## ✅ **DEFINITION OF DONE**

### **JWT Handling Complete**
- [ ] Custom claims structure implemented
- [ ] JWT validation optimized
- [ ] Token refresh handling automatic
- [ ] Permissions system functional

### **Security Validated**
- [ ] Claims tampering detection
- [ ] Secure token storage practices
- [ ] Permission enforcement working

### **Performance Optimized**
- [ ] JWT validation <10ms average
- [ ] Efficient claims caching
- [ ] Minimal token refresh overhead

---

**Status**: Ready for Implementation  
**Risk**: Low