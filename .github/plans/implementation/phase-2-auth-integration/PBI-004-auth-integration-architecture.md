# PBI-004: Auth Integration Architecture

**Epic**: Phase 2 - Supabase Auth Integration  
**Priority**: Critical  
**Effort**: 2 días  
**Dependencies**: Phase 1 Complete  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Implement auth-first architecture donde Supabase maneja 90% de autenticación y JWT validation, mientras FastAPI actúa como auth-aware gateway. Eliminar custom auth logic y centralizar en Supabase Auth con JWKS validation.

### **Architecture Principles**
1. **Supabase Auth Responsibility** - User creation, password reset, JWT issuing
2. **FastAPI Gateway Role** - JWT validation, tenant resolution, business logic routing  
3. **Zero Custom Auth** - Remove all local auth logic, passwords, session management
4. **Tenant-Aware Auth** - JWT claims include tenant context for multi-tenancy

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: Supabase Auth Integration**
- [ ] JWKS-based JWT validation in FastAPI
- [ ] Automatic JWT refresh handling
- [ ] Supabase user management via Admin API
- [ ] Secure service_role key usage

### **AC-2: Custom Auth Elimination**
- [ ] Remove all password storage/validation
- [ ] Remove custom JWT signing logic  
- [ ] Remove session management middleware
- [ ] Remove username/password endpoints

### **AC-3: Tenant-Aware Auth Flow**
- [ ] JWT claims include tenant_id
- [ ] Automatic tenant resolution from auth
- [ ] Auth middleware sets tenant context
- [ ] Multi-tenant user management

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: JWKS Integration (4 hours)**

```python
# backend/app/core/auth.py
import httpx
import jwt
from jwt import PyJWKClient
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from functools import lru_cache
import asyncio
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

class SupabaseAuth:
    def __init__(self, supabase_url: str, jwks_url: str):
        self.supabase_url = supabase_url
        self.jwks_url = jwks_url
        self.jwk_client = PyJWKClient(jwks_url)
        self._jwks_cache = None
        self._cache_expiry = None
        
    async def validate_jwt(self, token: str) -> Dict[str, Any]:
        """Validate JWT token using JWKS"""
        try:
            # Get signing key
            signing_key = self.jwk_client.get_signing_key_from_jwt(token)
            
            # Decode and validate
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience="authenticated",  # Supabase default audience
                options={"verify_exp": True}
            )
            
            return payload
            
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError as e:
            raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
            
    async def get_user_info(self, user_id: str, service_key: str) -> Dict[str, Any]:
        """Get user info from Supabase Admin API"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.supabase_url}/auth/v1/admin/users/{user_id}",
                headers={
                    "Authorization": f"Bearer {service_key}",
                    "apikey": service_key
                }
            )
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(status_code=404, detail="User not found")

# FastAPI dependencies
security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    supabase_auth: SupabaseAuth = Depends(get_supabase_auth)
) -> Dict[str, Any]:
    """Extract and validate current user from JWT"""
    token = credentials.credentials
    payload = await supabase_auth.validate_jwt(token)
    
    return {
        "user_id": payload.get("sub"),
        "email": payload.get("email"), 
        "role": payload.get("role", "authenticated"),
        "tenant_id": payload.get("tenant_id"),  # Custom claim
        "exp": payload.get("exp")
    }

@lru_cache()
def get_supabase_auth() -> SupabaseAuth:
    from backend.app.core.config import get_settings
    settings = get_settings()
    return SupabaseAuth(
        supabase_url=settings.SUPABASE_URL,
        jwks_url=f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json"
    )
```

### **Step 2: Tenant Resolution Enhancement (3 hours)**

```python
# backend/app/core/middleware/auth_tenant.py
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, HTTPException
from backend.app.core.auth import get_supabase_auth
from backend.app.core.database import get_master_db
from sqlalchemy import text

class AuthTenantMiddleware(BaseHTTPMiddleware):
    """Combined auth + tenant resolution middleware"""
    
    async def dispatch(self, request: Request, call_next):
        # Skip auth for public endpoints
        if self._is_public_endpoint(request.url.path):
            response = await call_next(request)
            return response
            
        # Extract JWT token
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing or invalid auth header")
            
        token = auth_header.split(" ")[1]
        
        try:
            # Validate token and extract claims
            supabase_auth = get_supabase_auth()
            user_payload = await supabase_auth.validate_jwt(token)
            
            # Set auth context
            request.state.user_id = user_payload.get("sub")
            request.state.user_email = user_payload.get("email")
            request.state.user_role = user_payload.get("role", "authenticated")
            
            # Resolve tenant
            tenant_id = await self._resolve_tenant(request, user_payload)
            request.state.tenant_id = tenant_id
            request.state.tenant_schema = f"tenant_{tenant_id:06d}"
            
            response = await call_next(request)
            return response
            
        except Exception as e:
            raise HTTPException(status_code=401, detail=str(e))
    
    def _is_public_endpoint(self, path: str) -> bool:
        """Check if endpoint is public (no auth required)"""
        public_paths = [
            "/health",
            "/docs", 
            "/openapi.json",
            "/auth/login",  # Keep for transition period
            "/auth/signup"
        ]
        return any(path.startswith(p) for p in public_paths)
    
    async def _resolve_tenant(self, request: Request, user_payload: dict) -> int:
        """Resolve tenant_id from JWT claims or database lookup"""
        
        # Method 1: From JWT custom claim (preferred)
        tenant_id = user_payload.get("tenant_id")
        if tenant_id:
            return int(tenant_id)
        
        # Method 2: From Host header (subdomain routing)
        host = request.headers.get("host", "")
        if host:
            tenant_id = await self._resolve_tenant_from_host(host)
            if tenant_id:
                return tenant_id
        
        # Method 3: From database (tenant_users lookup)
        user_id = user_payload.get("sub")
        if user_id:
            tenant_id = await self._resolve_tenant_from_db(user_id)
            if tenant_id:
                return tenant_id
                
        raise HTTPException(status_code=403, detail="No tenant access found")
    
    async def _resolve_tenant_from_host(self, host: str) -> Optional[int]:
        """Resolve tenant from subdomain"""
        # Format: tenant-123.domain.com → tenant_id = 123
        if "tenant-" in host:
            try:
                tenant_part = host.split(".")[0]  # tenant-123
                tenant_id = int(tenant_part.split("-")[1])  # 123
                return tenant_id
            except (IndexError, ValueError):
                pass
        return None
        
    async def _resolve_tenant_from_db(self, user_id: str) -> Optional[int]:
        """Resolve tenant from public.tenant_users"""
        async with get_master_db() as db:
            result = await db.execute(
                text("SELECT tenant_id FROM public.tenant_users WHERE auth_user_id = :user_id"),
                {"user_id": user_id}
            )
            row = result.first()
            return row.tenant_id if row else None
```

### **Step 3: Remove Custom Auth Logic (2 hours)**

```python
# Migration script to clean up custom auth
# backend/scripts/remove_custom_auth.py

import os
from pathlib import Path

def remove_custom_auth_files():
    """Remove custom auth-related files"""
    files_to_remove = [
        "backend/app/core/security.py",  # Old custom JWT logic
        "backend/app/utils/auth.py",    # Custom password utils
        "backend/app/routers/auth.py",  # Custom login endpoints
    ]
    
    for file_path in files_to_remove:
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"Removed: {file_path}")

def update_router_imports():
    """Update routers to remove custom auth dependencies"""
    router_updates = {
        "backend/app/routers/inventory.py": {
            "remove_imports": [
                "from backend.app.core.security import get_current_user",
                "from backend.app.utils.auth import verify_password"
            ],
            "add_imports": [
                "from backend.app.core.auth import get_current_user"
            ]
        },
        # Similar updates for other routers
    }
    
    for router_file, updates in router_updates.items():
        if os.path.exists(router_file):
            with open(router_file, 'r') as f:
                content = f.read()
            
            # Remove old imports
            for old_import in updates["remove_imports"]:
                content = content.replace(old_import, "")
            
            # Add new imports  
            for new_import in updates["add_imports"]:
                if new_import not in content:
                    # Add after existing imports
                    lines = content.split('\n')
                    import_lines = [i for i, line in enumerate(lines) if line.startswith('from ') or line.startswith('import ')]
                    if import_lines:
                        last_import_idx = max(import_lines)
                        lines.insert(last_import_idx + 1, new_import)
                        content = '\n'.join(lines)
            
            with open(router_file, 'w') as f:
                f.write(content)
            
            print(f"Updated: {router_file}")

if __name__ == "__main__":
    remove_custom_auth_files()
    update_router_imports()
    print("Custom auth cleanup complete!")
```

### **Step 4: Supabase User Management (3 hours)**

```python
# backend/app/services/user_management.py
from backend.app.core.auth import SupabaseAuth
from backend.app.core.config import get_settings
import httpx
from typing import Dict, Any, Optional

class SupabaseUserManager:
    def __init__(self):
        self.settings = get_settings()
        self.supabase_auth = SupabaseAuth(
            self.settings.SUPABASE_URL,
            f"{self.settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json"
        )
    
    async def create_tenant_user(
        self, 
        email: str, 
        tenant_id: int,
        role: str = "tenant_admin",
        send_invite: bool = True
    ) -> Dict[str, Any]:
        """Create user with tenant context"""
        
        async with httpx.AsyncClient() as client:
            # Create user via Supabase Admin API
            user_data = {
                "email": email,
                "email_confirm": True,  # Auto-confirm for admin-created users
                "user_metadata": {
                    "tenant_id": tenant_id,
                    "role": role
                }
            }
            
            if send_invite:
                user_data["password"] = None  # Will trigger invite email
            
            response = await client.post(
                f"{self.settings.SUPABASE_URL}/auth/v1/admin/users",
                json=user_data,
                headers={
                    "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
                    "apikey": self.settings.SUPABASE_SERVICE_ROLE_KEY,
                    "Content-Type": "application/json"
                }
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail=f"User creation failed: {response.text}")
            
            user = response.json()
            
            # Add to tenant_users mapping
            await self._add_tenant_user_mapping(user["id"], tenant_id, role)
            
            return user
    
    async def _add_tenant_user_mapping(self, user_id: str, tenant_id: int, role: str):
        """Add user-tenant mapping in public.tenant_users"""
        from backend.app.core.database import get_master_db
        from sqlalchemy import text
        
        async with get_master_db() as db:
            await db.execute(
                text("""
                    INSERT INTO public.tenant_users (auth_user_id, tenant_id, role)
                    VALUES (:user_id, :tenant_id, :role)
                    ON CONFLICT (auth_user_id, tenant_id) DO UPDATE SET
                        role = EXCLUDED.role,
                        updated_at = now()
                """),
                {"user_id": user_id, "tenant_id": tenant_id, "role": role}
            )
            await db.commit()
    
    async def update_user_tenant_claims(self, user_id: str, tenant_id: int):
        """Update user metadata with tenant claims for JWT"""
        async with httpx.AsyncClient() as client:
            response = await client.put(
                f"{self.settings.SUPABASE_URL}/auth/v1/admin/users/{user_id}",
                json={
                    "user_metadata": {
                        "tenant_id": tenant_id
                    }
                },
                headers={
                    "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
                    "apikey": self.settings.SUPABASE_SERVICE_ROLE_KEY
                }
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail=f"User update failed: {response.text}")
            
            return response.json()
```

---

## 🧪 **TESTING REQUIREMENTS**

### **Integration Tests**
```python
# backend/tests/auth/test_supabase_integration.py
import pytest
from backend.app.core.auth import SupabaseAuth
from backend.app.services.user_management import SupabaseUserManager

class TestSupabaseAuthIntegration:
    async def test_jwks_validation(self):
        """Test JWKS-based JWT validation"""
        
    async def test_tenant_resolution_from_jwt(self):
        """Test tenant_id resolution from JWT claims"""
        
    async def test_user_creation_with_tenant(self):
        """Test user creation includes tenant context"""
        
    async def test_auth_middleware_flow(self):
        """Test complete auth + tenant resolution middleware"""
```

---

## ✅ **DEFINITION OF DONE**

### **Auth Integration Complete**
- [ ] JWKS validation working
- [ ] Custom auth logic removed
- [ ] Supabase user management functional
- [ ] Auth middleware handles tenant resolution

### **Security Validated**
- [ ] JWT validation comprehensive
- [ ] Service role key secure
- [ ] No auth data stored locally

### **Ready for Next Phase**
- [ ] All auth flows tested
- [ ] FastAPI acts as auth-aware gateway
- [ ] Ready for Phase 3 (Gateway Refactor)

---

**Status**: Ready for Implementation  
**Risk**: Medium (Auth migration)