# PBI-008: Security Headers & Rate Limiting

## Epic
Fase 4 - Security & DNS Enhancement

## Resumen  
Implementar security headers comprehensivos y rate limiting inteligente para proteger el backend FastAPI y Edge Functions contra ataques comunes y abuso de recursos.

## Descripción Técnica
Añadir middleware de seguridad para headers HTTP estándar, implementar rate limiting por tenant/endpoint, y establecer protecciones contra ataques comunes (CSRF, XSS, etc.).

## User Stories
- **Como** administrador de sistema
- **Quiero** protecciones de seguridad robustas en el backend
- **Para** prevenir ataques y mantener disponibilidad del servicio

## Security Headers Implementation
```python
# Security Headers Middleware
class SecurityHeadersMiddleware:
    def add_security_headers(self, response: Response):
        response.headers.update({
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY", 
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
        })
```

## Rate Limiting Strategy  
```python
# Intelligent Rate Limiting
class TenantAwareRateLimit:
    limits = {
        "auth_endpoints": "5/minute",      # Login attempts
        "admin_operations": "100/hour",    # Admin actions  
        "api_calls": "1000/hour",         # General API
        "reports": "50/hour"              # Heavy queries
    }
    
    def check_rate_limit(self, tenant_id: str, endpoint_group: str, user_id: str):
        # Per-tenant + per-user rate limiting
        key = f"{tenant_id}:{endpoint_group}:{user_id}"
        return redis.check_limit(key, self.limits[endpoint_group])
```

## Acceptance Criteria
- [ ] Security headers aplicados a todas las respuestas
- [ ] Rate limiting implementado por tenant + endpoint group
- [ ] CORS configurado dinámicamente por tenant origins  
- [ ] Protection contra brute force attacks en login
- [ ] Request size limits configurables
- [ ] IP-based rate limiting para endpoints públicos
- [ ] Audit logging para security events
- [ ] Graceful degradation cuando rate limit excedido

## Security Headers Coverage
- ✅ `X-Content-Type-Options`: Prevent MIME sniffing  
- ✅ `X-Frame-Options`: Prevent clickjacking
- ✅ `X-XSS-Protection`: Enable XSS filtering
- ✅ `Strict-Transport-Security`: Force HTTPS
- ✅ `Content-Security-Policy`: Control resource loading
- ✅ `Referrer-Policy`: Control referrer information
- ✅ `Permissions-Policy`: Control browser features

## Rate Limiting Tiers
| Endpoint Group | Limit | Scope | Reset Period |
|---------------|-------|-------|--------------|
| Authentication | 5/min | per-IP + per-tenant | 1 minute |
| Admin Operations | 100/hour | per-user + per-tenant | 1 hour |  
| API Calls | 1000/hour | per-user + per-tenant | 1 hour |
| Reports | 50/hour | per-user + per-tenant | 1 hour |
| Public Endpoints | 20/min | per-IP | 1 minute |

## Implementation Files
- `backend/app/core/middleware/security.py` (new)
- `backend/app/core/middleware/rate_limit.py` (new)
- `backend/app/core/config.py` (add security config)
- `backend/main.py` (register middleware)
- `backend/tests/unit/test_security_middleware.py` (new)
- `backend/tests/integration/test_rate_limiting.py` (new)

## Configuration
```python
# Settings additions
class Settings:
    # Security Headers
    SECURITY_HEADERS_ENABLED: bool = True
    CSP_POLICY: str = "default-src 'self'"
    HSTS_MAX_AGE: int = 31536000
    
    # Rate Limiting  
    RATE_LIMITING_ENABLED: bool = True
    RATE_LIMIT_STORAGE: str = "redis://localhost:6379/1"
    DEFAULT_RATE_LIMIT: str = "1000/hour"
    
    # Request Limits
    MAX_REQUEST_SIZE: int = 10 * 1024 * 1024  # 10MB
    MAX_UPLOAD_SIZE: int = 5 * 1024 * 1024    # 5MB
```

## Attack Protection
- **Brute Force**: Exponential backoff for failed login attempts
- **DDoS**: Rate limiting + IP blocking for excessive requests  
- **CSRF**: SameSite cookies + CSRF tokens for state-changing operations
- **XSS**: Content Security Policy + input validation
- **Injection**: Parameterized queries (already handled by Edge Functions)

## Monitoring & Alerts
- Rate limit violations logged with tenant/user context
- Security header compliance monitoring
- Failed authentication attempt tracking  
- Suspicious request pattern detection
- Dashboard for security metrics

## Dependencies
- Optional: Redis for rate limiting storage (can fallback to in-memory)
- Integrates with: existing middleware stack
- Complements: tenant security and Edge Function protections

## Definition of Done
- [ ] Security headers applied to all responses
- [ ] Rate limiting functional for all endpoint groups
- [ ] Security events logged with proper context
- [ ] Performance impact < 5ms per request
- [ ] Configuration allows easy adjustment of limits
- [ ] Tests cover security edge cases and rate limit scenarios

## Priority: Medium  
## Effort: 3 story points
## Assignee: Backend Team