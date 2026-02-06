# PBI-007: DNS Tenant Routing Enhancement

## Epic  
Fase 4 - Security & DNS Enhancement

## Resumen
Refinar el sistema DNS-based tenant routing existente, optimizando la resolución de tenant y añadiendo cache layers para mejorar performance y confiabilidad.

## Descripción Técnica
Mejorar el TenantMiddleware actual para incluir cache inteligente, fallback mechanisms, y mejor handling de subdominios complejos, integrándose con el sistema de tenant tokens.

## User Stories
- **Como** usuario final
- **Quiero** que `tenant-000001.midominio.com` resuelva rápidamente mi tienda
- **Para** tener una experiencia fluida sin latencias de DNS lookup

## Current vs Enhanced
### Current State
```python
# TenantMiddleware simple
host = request.headers.get("Host")
tenant_id = resolve_from_host_map(host)  # JSON lookup
request.state.tenant_id = tenant_id
```

### Enhanced State  
```python
# Enhanced TenantMiddleware with cache + fallback
tenant_id = await resolve_tenant_optimized(request)
# 1. Check tenant_token cookie first (fastest)
# 2. Check in-memory DNS cache  
# 3. Query public.tenants by domain (with cache)
# 4. Fallback to TENANT_HOST_MAP_JSON
# 5. Dev fallback via X-Tenant-ID header
```

## Acceptance Criteria
- [ ] In-memory DNS cache con TTL configurable (default 5min)
- [ ] Fallback chain: cookie → memory cache → DB cache → JSON map → dev header
- [ ] Wildcard subdomain support: `*.tenant-000001.midominio.com` → `tenant_000001`
- [ ] Custom domain support: `mirestaurante.com` → `tenant_000001` (via DB lookup)
- [ ] Metrics: resolution time, cache hit rates, fallback usage
- [ ] Health checks: validate tenant resolution is working
- [ ] Config validation: ensure TENANT_HOST_MAP_JSON is valid JSON

## Technical Enhancement
```python
# Enhanced resolution with cache layers
class EnhancedTenantResolver:
    def __init__(self):
        self.dns_cache: Dict[str, str] = {}  # host → tenant_id
        self.cache_ttl = 300  # 5 minutes
        
    async def resolve_tenant_optimized(self, request: Request) -> str:
        # Layer 1: Tenant token cookie (fastest)
        if tenant_token := request.cookies.get("tenant_token"):
            if self.validate_tenant_token(tenant_token):
                return extract_tenant_from_token(tenant_token)
        
        # Layer 2: In-memory DNS cache  
        host = request.headers.get("Host")
        if cached := self.dns_cache.get(host):
            return cached
            
        # Layer 3: Database lookup with cache
        if tenant_id := await self.lookup_tenant_by_domain(host):
            self.dns_cache[host] = tenant_id  # Cache result
            return tenant_id
            
        # Layer 4: Fallback to JSON map
        return self.fallback_json_lookup(host)
```

## Files to Modify
- `backend/app/core/middleware/tenant.py` (enhance existing)
- `backend/app/core/config.py` (add cache config)
- `backend/app/core/tenant_resolver.py` (new - extract logic)
- `backend/tests/unit/test_tenant_resolver.py` (new)
- `backend/tests/integration/test_dns_routing.py` (new)

## Performance Targets
- Tenant resolution < 10ms (with cache hit)
- Cache hit rate > 90% after warmup
- Fallback resolution < 100ms  
- Support 1000+ concurrent tenant resolutions

## Security Enhancements
- Validate tenant domains against whitelist
- Rate limiting for DNS lookup operations
- Audit logging for suspicious domain requests  
- Protection against subdomain takeover attacks

## Monitoring & Observability
- Metrics: resolution_time, cache_hit_rate, fallback_usage
- Alerts: high resolution times, cache misses, failed lookups
- Dashboard: tenant resolution health per domain

## Dependencies
- Integrates with: PBI-001 (Tenant Token System)
- Enhances: existing TenantMiddleware
- Prepares for: production multi-domain deployment

## Definition of Done
- [ ] Enhanced tenant resolver passes all tests
- [ ] Performance targets met under load testing
- [ ] Cache invalidation works correctly
- [ ] Fallback mechanisms handle edge cases
- [ ] Monitoring dashboards show resolution health
- [ ] Documentation updated with new resolution flow

## Priority: Medium
## Effort: 5 story points  
## Assignee: Backend Team