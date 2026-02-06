# PBI-006: FastAPI Gateway Refactor

**Epic**: Phase 3 - Gateway Architecture Implementation  
**Priority**: Critical  
**Effort**: 2 días  
**Dependencies**: Phase 2 Complete  
**Assignee**: Backend Developer  

---

## 📋 **DESCRIPCIÓN**

Transform FastAPI from direct database application to auth-aware gateway que route requests to appropriate Edge Functions or RPCs. Implement request proxying, response transformation, y maintain backward compatibility während migration.

### **Gateway Responsibilities**
1. **Request Authentication** - JWT validation + tenant resolution
2. **Request Routing** - Route to Edge Functions vs direct DB access
3. **Response Transformation** - Standardize responses across sources
4. **Backwards Compatibility** - Maintain existing endpoints during transition

---

## 🎯 **ACCEPTANCE CRITERIA**

### **AC-1: Gateway Architecture**
- [ ] FastAPI acts as intelligent proxy
- [ ] Request routing based on endpoint patterns
- [ ] Response standardization across sources
- [ ] Error handling unified

### **AC-2: Edge Function Integration**
- [ ] Automatic routing to Edge Functions where available
- [ ] Fallback to direct DB access for missing functions
- [ ] Edge Function error handling
- [ ] Response format consistency

### **AC-3: Backward Compatibility**
- [ ] Existing endpoints continue working
- [ ] Gradual migration without breaking changes
- [ ] API contract preservation
- [ ] Performance maintained or improved

---

## 🛠️ **IMPLEMENTATION STEPS**

### **Step 1: Gateway Architecture Base (4 hours)**

```python
# backend/app/core/gateway.py
from enum import Enum
from typing import Dict, Any, Optional, Tuple
import httpx
import json
from fastapi import Request, HTTPException
from backend.app.core.jwt_claims import JWTClaims
from backend.app.core.config import get_settings
import logging

logger = logging.getLogger(__name__)

class RequestSource(str, Enum):
    """Where request should be handled"""
    EDGE_FUNCTION = "edge_function"
    DIRECT_DB = "direct_db"
    HYBRID = "hybrid"  # Edge function + DB enrichment

class GatewayRouter:
    """Intelligent request routing"""
    
    def __init__(self):
        self.settings = get_settings()
        self.edge_functions_map = self._build_edge_functions_map()
        self.route_table = self._build_route_table()
    
    def _build_edge_functions_map(self) -> Dict[str, str]:
        """Map endpoint patterns to Edge Function names"""
        return {
            # Business operations
            "/api/business/ingredients": "business-operations",
            "/api/business/products": "business-operations", 
            "/api/business/tables": "business-operations",
            "/api/business/orders": "business-operations",
            
            # Tenant management
            "/api/tenants": "tenant-management",
            "/api/super-admin/stores": "tenant-management",
            
            # Reports (future)
            "/api/reports/*": "reports-generator",
            
            # Auth flows
            "/api/auth/tenant-login": "tenant-auth-flow"
        }
    
    def _build_route_table(self) -> Dict[str, RequestSource]:
        """Build routing decision table"""
        return {
            # Edge Function routes (preferred)
            "/api/business/*": RequestSource.EDGE_FUNCTION,
            "/api/tenants/*": RequestSource.EDGE_FUNCTION,
            "/api/super-admin/stores": RequestSource.EDGE_FUNCTION,
            
            # Direct DB routes (legacy/specific)
            "/api/inventory/*": RequestSource.DIRECT_DB,  # Complex business logic
            "/api/cashier/*": RequestSource.DIRECT_DB,    # Real-time requirements
            
            # Hybrid routes
            "/api/reports/*": RequestSource.HYBRID,       # DB query + format
        }
    
    def determine_request_source(self, request: Request) -> Tuple[RequestSource, str]:
        """Determine how to handle request"""
        path = request.url.path
        
        # Check exact matches first
        if path in self.edge_functions_map:
            return RequestSource.EDGE_FUNCTION, self.edge_functions_map[path]
        
        # Check pattern matches
        for pattern, source in self.route_table.items():
            if self._match_pattern(path, pattern):
                if source == RequestSource.EDGE_FUNCTION:
                    edge_func = self._get_edge_function_for_pattern(pattern)
                    return source, edge_func
                return source, ""
        
        # Default to direct DB
        return RequestSource.DIRECT_DB, ""
    
    def _match_pattern(self, path: str, pattern: str) -> bool:
        """Simple pattern matching with wildcards"""
        if pattern.endswith("/*"):
            prefix = pattern[:-2]
            return path.startswith(prefix)
        return path == pattern
    
    def _get_edge_function_for_pattern(self, pattern: str) -> str:
        """Get Edge Function name for pattern"""
        pattern_to_function = {
            "/api/business/*": "business-operations",
            "/api/tenants/*": "tenant-management",
            "/api/reports/*": "reports-generator"
        }
        return pattern_to_function.get(pattern, "")

class EdgeFunctionClient:
    """Client for calling Supabase Edge Functions"""
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = f"{self.settings.SUPABASE_URL}/functions/v1"
        
    async def call_function(
        self,
        function_name: str,
        request: Request,
        claims: JWTClaims,
        payload: Optional[Dict[str, Any]] = None
    ) -> Tuple[int, Dict[str, Any]]:
        """Call Edge Function and return response"""
        
        try:
            # Prepare headers
            headers = {
                "Authorization": f"Bearer {self.settings.SUPABASE_ANON_KEY}",
                "Content-Type": "application/json",
                "x-tenant-id": str(claims.tenant_id) if claims.tenant_id else "",
                "x-user-id": claims.sub,
                "x-user-role": claims.tenant_role.value if claims.tenant_role else "",
            }
            
            # Prepare payload
            if payload is None:
                if request.method in ["POST", "PUT", "PATCH"]:
                    body = await request.body()
                    payload = json.loads(body) if body else {}
                else:
                    payload = {}
            
            # Add context to payload
            payload.update({
                "method": request.method,
                "path": request.url.path,
                "query_params": dict(request.query_params),
                "tenant_context": {
                    "tenant_id": claims.tenant_id,
                    "tenant_schema": claims.tenant_schema,
                    "user_id": claims.sub,
                    "user_role": claims.tenant_role.value if claims.tenant_role else None
                }
            })
            
            # Make request
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/{function_name}",
                    json=payload,
                    headers=headers
                )
                
                response_data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {"message": response.text}
                
                return response.status_code, response_data
                
        except httpx.TimeoutException:
            logger.error(f"Timeout calling Edge Function {function_name}")
            raise HTTPException(status_code=504, detail="Edge Function timeout")
        except Exception as e:
            logger.error(f"Error calling Edge Function {function_name}: {e}")
            raise HTTPException(status_code=502, detail="Edge Function error")

class ResponseTransformer:
    """Standardize responses across sources"""
    
    @staticmethod
    def standardize_response(
        source: RequestSource,
        status_code: int,
        data: Any,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Transform response to standard format"""
        
        response = {
            "success": status_code < 400,
            "status_code": status_code,
            "data": data,
            "metadata": metadata or {},
            "source": source.value
        }
        
        # Add pagination info if present
        if isinstance(data, dict) and "pagination" in data:
            response["pagination"] = data.pop("pagination")
        
        # Add error details for failures
        if status_code >= 400:
            response["error"] = {
                "code": status_code,
                "message": data.get("message", "Unknown error") if isinstance(data, dict) else str(data)
            }
        
        return response
    
    @staticmethod
    def transform_edge_function_response(response_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Edge Function response to standard format"""
        # Edge Functions should already return standard format,
        # but ensure consistency
        if "success" not in response_data:
            response_data["success"] = not response_data.get("error")
            
        if "source" not in response_data:
            response_data["source"] = "edge_function"
            
        return response_data
```

### **Step 2: Request Interceptor Middleware (2 hours)**

```python
# backend/app/core/middleware/gateway.py
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, Response
from backend.app.core.gateway import GatewayRouter, EdgeFunctionClient, ResponseTransformer, RequestSource
from backend.app.core.permissions import get_current_user_claims
import json

class GatewayMiddleware(BaseHTTPMiddleware):
    """Intercept requests and route to appropriate handler"""
    
    def __init__(self, app, enable_gateway: bool = True):
        super().__init__(app)
        self.enable_gateway = enable_gateway
        self.router = GatewayRouter()
        self.edge_client = EdgeFunctionClient()
        self.transformer = ResponseTransformer()
    
    async def dispatch(self, request: Request, call_next):
        # Skip gateway for specific paths
        if self._should_skip_gateway(request):
            return await call_next(request)
        
        # Skip if gateway disabled
        if not self.enable_gateway:
            return await call_next(request)
            
        try:
            # Determine routing
            source, edge_function_name = self.router.determine_request_source(request)
            
            if source == RequestSource.EDGE_FUNCTION:
                return await self._handle_edge_function(request, edge_function_name)
            elif source == RequestSource.HYBRID:
                return await self._handle_hybrid(request, call_next, edge_function_name)
            else:
                # Direct DB - continue normal flow
                return await call_next(request)
                
        except Exception as e:
            # Fallback to normal flow on gateway errors
            logger.warning(f"Gateway routing failed, falling back to direct: {e}")
            return await call_next(request)
    
    def _should_skip_gateway(self, request: Request) -> bool:
        """Check if request should skip gateway"""
        skip_paths = [
            "/health",
            "/docs",
            "/openapi.json",
            "/metrics"
        ]
        return any(request.url.path.startswith(path) for path in skip_paths)
    
    async def _handle_edge_function(self, request: Request, function_name: str) -> Response:
        """Route request to Edge Function"""
        
        # Get user claims (might be None for public endpoints)
        claims = None
        try:
            claims = await get_current_user_claims(
                authorization=request.headers.get("authorization")
            )
        except:
            # Public endpoint or auth will be handled by Edge Function
            pass
            
        # Call Edge Function
        status_code, response_data = await self.edge_client.call_function(
            function_name, request, claims
        )
        
        # Transform response
        standardized = self.transformer.transform_edge_function_response(response_data)
        
        return Response(
            content=json.dumps(standardized),
            status_code=status_code,
            headers={"content-type": "application/json"}
        )
    
    async def _handle_hybrid(self, request: Request, call_next, edge_function_name: str) -> Response:
        """Handle hybrid requests (try Edge Function, fallback to DB)"""
        
        try:
            # Try Edge Function first
            return await self._handle_edge_function(request, edge_function_name)
        except:
            # Fallback to direct DB
            logger.info(f"Edge Function {edge_function_name} failed, falling back to direct DB")
            return await call_next(request)
```

### **Step 3: API Versioning & Compatibility (2 hours)**

```python
# backend/app/core/versioning.py
from typing import Dict, Any, Optional
from fastapi import Request
from enum import Enum

class APIVersion(str, Enum):
    V1 = "v1"
    V2 = "v2"  # Gateway-enhanced version

class CompatibilityLayer:
    """Handle API version compatibility"""
    
    def __init__(self):
        self.v1_to_v2_mappings = self._build_compatibility_mappings()
    
    def _build_compatibility_mappings(self) -> Dict[str, str]:
        """Map v1 endpoints to v2 equivalents"""
        return {
            "/api/inventory/ingredients": "/api/business/ingredients",
            "/api/products": "/api/business/products",
            "/api/tables": "/api/business/tables",
            "/api/orders": "/api/business/orders"
        }
    
    def get_api_version(self, request: Request) -> APIVersion:
        """Determine API version from request"""
        
        # Check header
        version_header = request.headers.get("X-API-Version")
        if version_header:
            return APIVersion(version_header.lower())
        
        # Check path prefix
        if request.url.path.startswith("/api/v2/"):
            return APIVersion.V2
        elif request.url.path.startswith("/api/v1/"):
            return APIVersion.V1
        
        # Default to v1 for backwards compatibility
        return APIVersion.V1
    
    def transform_v1_to_v2_path(self, path: str) -> str:
        """Transform v1 path to v2 equivalent"""
        # Remove /api/v1 prefix if present
        if path.startswith("/api/v1"):
            path = path[6:]  # Remove /api/v1
            path = "/api" + path  # Add /api back
        
        # Apply mappings
        return self.v1_to_v2_mappings.get(path, path)
    
    def transform_response_for_version(
        self,
        response: Dict[str, Any],
        version: APIVersion
    ) -> Dict[str, Any]:
        """Transform response based on API version"""
        
        if version == APIVersion.V1:
            # Remove v2-specific fields for v1 compatibility
            v1_response = response.copy()
            v1_response.pop("metadata", None)
            v1_response.pop("source", None)
            
            # For v1, return data directly if it's a simple success
            if response.get("success") and "data" in response:
                return response["data"]
            
            return v1_response
        
        return response  # v2 gets full response
```

### **Step 4: Integration with FastAPI Main App (1 hour)**

```python
# backend/main.py - Update to include gateway
from fastapi import FastAPI
from backend.app.core.middleware.gateway import GatewayMiddleware
from backend.app.core.middleware.auth_tenant import AuthTenantMiddleware
from backend.app.core.config import get_settings

settings = get_settings()
app = FastAPI(title="SETOI Gateway API", version="2.0.0")

# Add middleware in correct order
app.add_middleware(
    GatewayMiddleware,
    enable_gateway=settings.ENABLE_GATEWAY  # Feature flag
)

app.add_middleware(AuthTenantMiddleware)

# Include legacy routers for backward compatibility
from backend.app.routers import inventory, products, tables, orders
app.include_router(inventory.router)  # Will be intercepted by gateway if enabled
app.include_router(products.router)
app.include_router(tables.router)  
app.include_router(orders.router)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "2.0.0", "gateway": settings.ENABLE_GATEWAY}

# V2 API status endpoint
@app.get("/api/v2/status")
async def api_v2_status():
    """V2 API status and capabilities"""
    return {
        "version": "2.0.0",
        "features": {
            "gateway_routing": settings.ENABLE_GATEWAY,
            "edge_functions": True,
            "auth_integration": True,
            "multi_tenant": True
        }
    }
```

---

## 🧪 **TESTING REQUIREMENTS**

### **Gateway Integration Tests**
```python
# backend/tests/gateway/test_gateway_routing.py
class TestGatewayRouting:
    async def test_edge_function_routing(self):
        """Test requests route to Edge Functions"""
        
    async def test_direct_db_fallback(self):
        """Test fallback to direct DB access"""
        
    async def test_response_standardization(self):
        """Test response format consistency"""
        
    async def test_api_version_compatibility(self):
        """Test v1/v2 API compatibility"""
        
    async def test_auth_context_propagation(self):
        """Test auth context passed to Edge Functions"""
```

---

## ✅ **DEFINITION OF DONE**

### **Gateway Architecture Complete**
- [ ] Request routing functional
- [ ] Edge Function integration working
- [ ] Response transformation consistent
- [ ] API versioning implemented

### **Compatibility Maintained**
- [ ] All v1 endpoints working
- [ ] Gradual migration possible
- [ ] Performance not degraded

### **Ready for Business Migration**
- [ ] Gateway tested end-to-end
- [ ] Monitoring and logging in place
- [ ] Ready for Phase 4 (Business Migration)

---

**Status**: Ready for Implementation  
**Risk**: Medium (Architectural change)