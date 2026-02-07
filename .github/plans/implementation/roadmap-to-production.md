# 🚀 ROADMAP TO PRODUCTION: Auth-First Architecture + Database Unification

**Project**: SETOI Backend - Supabase Auth + Edge Functions + Schema Unification + Billing Integration  
**Goal**: Production-ready auth-first architecture with unified database schema and electronic billing  
**Timeline**: 7 phases, 20 PBIs, ~18 días de desarrollo senior  
**Target**: Scalable, secure, maintainable system ready for enterprise use with integrated billing  

---

## 📋 **EXECUTIVE SUMMARY**

### **Current State**
- ❌ Multiple inconsistent database schemas (user_account vs employees vs test schemas)  
- ❌ Custom auth logic mixed with business logic
- ❌ Direct DB access in FastAPI routers
- ❌ Business functions scattered between supabase/ and supabase_copy/
- ❌ Test infrastructure fragmented
- ✅ Basic tenant provisioning working
- ✅ Edge Functions foundation established
- ✅ Supabase Auth infrastructure ready

### **Target State**  
- ✅ **Unified Schema**: Single source of truth para tenant structure
- ✅ **Auth-First**: 90% auth handled by Supabase, FastAPI as gateway
- ✅ **Zero Direct DB**: All business logic via Edge Functions + RPCs
- ✅ **Enterprise Security**: RLS + JWT + audit trail + monitoring
- ✅ **Test Coverage**: Unit + Integration + E2E + Performance
- ✅ **Production Ready**: Monitoring, scaling, CI/CD, documentation

---

## 🗓️ **TIMELINE & PHASES**

| Phase | Duration | PBIs | Focus | Dependencies |
|-------|----------|------|--------|--------------|
| **Phase 1** | 3 días | PBI-001 to PBI-003 | Database Unification + Billing Schema | Schema analysis |
| **Phase 2** | 3 días | PBI-004 to PBI-006 | Auth Integration | Phase 1 complete |
| **Phase 3** | 2 días | PBI-007 to PBI-008 | Gateway Refactor | Phase 2 complete |
| **Phase 4** | 3 días | PBI-009 to PBI-011 | Business Migration | Phase 3 complete |
| **Phase 5** | 2 días | PBI-012 to PBI-014 | Billing Integration | Phase 4 complete |
| **Phase 6** | 2 días | PBI-015 to PBI-017 | Testing Integration | Phase 5 complete |
| **Phase 7** | 3 días | PBI-018 to PBI-020 | Production Deployment | All phases complete |

**Total Duration**: 18 días de desarrollo + 2 días buffer = 20 días to production

---

## 🎯 **PHASE BREAKDOWN**

### **PHASE 1: DATABASE UNIFICATION + BILLING SCHEMA (3 días)**
**Goal**: Resolver inconsistencias de schema y crear estructura unificada con soporte para facturación

| PBI | Título | Effort | Description |
|-----|--------|--------|-------------|
| PBI-001 | Schema Template Unification + Billing | 1 día | Template unificado: auth + business + billing tables (billing_resolutions, invoices) |
| PBI-002 | RLS Auto-Application + Billing | 1 día | RLS automático para todas las tablas incluendo billing con tenant isolation |
| PBI-003 | Data Migration Strategy | 1 día | Migrar datos existentes al schema unificado + setup inicial billing |

**Key Deliverables**:
- ✅ `unified_tenant_template_v3.sql` con auth + business + billing tables
- ✅ RLS policies para billing tables con tenant isolation completo
- ✅ Datos existentes migrados + estructura billing lista
- ✅ Tests de integridad de schema funcionando con billing

### **PHASE 2: AUTH INTEGRATION (3 días)**
**Goal**: Integrar Supabase Auth como single source of truth

| PBI | Título | Effort | Description |
|-----|--------|--------|-------------|
| PBI-004 | Supabase Auth Integration | 1 día | JWT validation + claims extraction + user context |
| PBI-005 | JWT Handling Refactor | 1 día | Refactor auth flow para usar solo Supabase JWT |
| PBI-006 | Tenant Middleware Auth | 1 día | TenantMiddleware auth-aware con JWT claims |

**Key Deliverables**:
- ✅ JWT validation usando Supabase JWKS
- ✅ Auth context injection en request flow
- ✅ Tenant resolution desde JWT claims
- ✅ Auth dependencies refactorizadas

### **PHASE 3: GATEWAY REFACTOR (2 días)**
**Goal**: Convertir FastAPI en auth-aware gateway

| PBI | Título | Effort | Description |
|-----|--------|--------|-------------|
| PBI-007 | FastAPI Auth Gateway | 1 día | Refactor routers para actuar como proxy auth-aware |
| PBI-008 | Edge Function Client | 1 día | Cliente optimizado para Edge Functions con JWT passthrough |

**Key Deliverables**:
- ✅ FastAPI como lightweight gateway sin business logic
- ✅ JWT passthrough hacia Edge Functions
- ✅ Error handling centralizado para auth
- ✅ API compatibility mantenida

### **PHASE 4: BUSINESS MIGRATION (3 días)**
**Goal**: Migrar business logic a Edge Functions con schema unificado

| PBI | Título | Effort | Description |
|-----|--------|--------|-------------|
| PBI-009 | RPCs Business Migration | 1 día | Migrar RPCs de supabase_copy/ con schema unificado |
| PBI-010 | Edge Functions Migration | 1 día | Migrar 4 Edge Functions con auth context |
| PBI-011 | SQLAlchemy Models Sync | 1 día | Sincronizar ORM models con schema unificado |

**Key Deliverables**:
- ✅ Business RPCs funcionando con schema unificado
- ✅ Edge Functions con auth context completo
- ✅ SQLAlchemy models sincronizados
- ✅ Business logic end-to-end funcionando

### **PHASE 5: BILLING INTEGRATION (2 días)**
**Goal**: Integrar facturación electrónica completa al sistema unificado

| PBI | Título | Effort | Description |
|-----|--------|--------|-------------|
| PBI-012 | Billing Schema Integration | 0.5 días | Integrar billing_resolutions e invoices al unified template |
| PBI-013 | Factus Edge Function Development | 1 día | Migrar servicio Factus a Edge Functions con auth context |
| PBI-014 | Billing Router Integration | 0.5 días | Integrar billing routers al sistema gateway + deprecate legacy |

**Key Deliverables**:
- ✅ Billing tables integradas al schema unificado con RLS
- ✅ Factus service como Edge Function con auth awareness
- ✅ Billing routers funcionando a través del gateway
- ✅ Legacy routers marcados como deprecados

### **PHASE 6: TESTING INTEGRATION (2 días)**
**Goal**: Test coverage completo para todo el sistema incluindo billing

| PBI | Título | Effort | Description |
|-----|--------|--------|-------------|
| PBI-015 | Unit Testing Suite + Billing | 0.5 días | Tests unitarios para auth, schema, business logic y billing |
| PBI-016 | Integration Testing + Billing | 1 día | Tests integración FastAPI ↔ Edge Functions ↔ DB ↔ Factus |
| PBI-017 | Bruno Collections Update + Billing | 0.5 días | Actualizar Bruno para new auth flow + business functions + billing |

**Key Deliverables**:
- ✅ 90%+ test coverage en componentes críticos incluindo billing
- ✅ Integration tests end-to-end funcionando con Factus
- ✅ Bruno collections actualizadas con billing endpoints
- ✅ Performance tests baseline establecido para billing

### **PHASE 7: PRODUCTION DEPLOYMENT (3 días)**
**Goal**: Sistema production-ready con monitoring, scaling y billing operativo

| PBI | Título | Effort | Description |
|-----|--------|--------|-------------|
| PBI-018 | Performance Optimization + Billing | 1 día | Optimización auth flow + DB queries + caching + billing performance |
| PBI-019 | Security Hardening + Billing | 1 día | Security audit + penetration testing + billing compliance |
| PBI-020 | Production Deployment + Billing | 1 día | CI/CD + monitoring + billing setup + documentation + go-live |

**Key Deliverables**:
- ✅ Performance optimizada (<50ms auth overhead, <200ms billing)
- ✅ Security hardened con billing compliance (DIAN requirements)
- ✅ Production deployment automatizado con billing configurado
- ✅ Monitoring y alertas operacionales para billing

---

## 🔄 **DEPENDENCIES & CRITICAL PATH**

### **Critical Path Dependencies**:
```mermaid
Phase 1 (DB+Billing) → Phase 2 (Auth) → Phase 3 (Gateway) → Phase 4 (Business) → Phase 5 (Billing) → Phase 6 (Tests) → Phase 7 (Production)
```

### **Parallel Execution Opportunities**:
- **Phase 2-3**: Auth integration puede empezar mientras gateway refactor se planea
- **Phase 4-5**: Business logic migration y billing schema preparation en paralelo
- **Phase 5-6**: Billing integration y testing suite pueden desarrollarse simultáneamente
- **Phase 6-7**: Performance optimization puede empezar durante testing

### **Risk Mitigation**:
- **Schema Migration Risk**: Backup completo + rollback strategy + testing en staging
- **Auth Integration Risk**: Gradual rollout + feature flags + monitoring
- **Performance Risk**: Load testing + performance budgets + optimization checkpoints

---

## 🎯 **SUCCESS CRITERIA**

### **Technical Metrics**
- **Auth Performance**: <50ms JWT validation per request
- **Database Consistency**: 100% schemas usando template unificado
- **Test Coverage**: >90% unit tests, >80% integration tests
- **Security**: 0 vulnerabilities en penetration testing
- **API Compatibility**: 100% existing endpoints funcionando

### **Business Metrics**
- **Developer Velocity**: 50% faster feature development
- **Operational Overhead**: 80% reduction via managed services
- **Scale Readiness**: 10,000 concurrent users capacity
- **Compliance**: SOC2/GDPR ready authentication

### **Production Readiness Checklist**
- [ ] All PBIs completed and tested
- [ ] Performance baselines established  
- [ ] Security audit passed
- [ ] Documentation complete
- [ ] Monitoring operational
- [ ] CI/CD pipeline validated
- [ ] Rollback procedures tested
- [ ] Team training completed

---

## 📚 **DOCUMENTATION DELIVERABLES**

### **Technical Documentation**
- **Architecture Decision Records** (ADRs) para major decisions
- **API Documentation** actualizada con auth flows
- **Database Schema Documentation** con unified structure
- **Security Runbook** para incident response
- **Performance Optimization Guide**

### **Operational Documentation**  
- **Deployment Guide** para production
- **Monitoring Playbook** para alertas y incidents
- **Backup & Recovery Procedures**
- **Scaling Guidelines** para growth
- **Developer Onboarding Guide**

---

## 🚨 **RISK REGISTER**

| Risk | Impact | Probability | Mitigation | Owner |
|------|--------|-------------|------------|--------|
| Schema migration data loss | High | Low | Full backup + testing + rollback | PBI-003 |
| Auth integration breaking existing flows | High | Medium | Gradual rollout + feature flags | PBI-004-006 |
| Performance degradation | Medium | Medium | Load testing + optimization | PBI-015 |
| Security vulnerabilities | High | Low | Security audit + penetration testing | PBI-016 |
| Timeline overrun | Medium | Medium | Buffer time + parallel execution | All phases |

---

## 📈 **POST-PRODUCTION ROADMAP**

### **Phase 7: Enhancement (Future)**
- Advanced role-based permissions
- Multi-region deployment
- Advanced analytics and reporting
- Mobile app authentication
- Third-party integrations

### **Phase 8: Scale (Future)**
- Microservices decomposition
- Event-driven architecture
- Advanced caching strategies
- Database sharding
- Global CDN integration

---

## ✅ **NEXT ACTIONS**

1. **Start Phase 1**: Comenzar con PBI-001 (Schema Template Unification)
2. **Environment Setup**: Preparar staging environment para testing
3. **Team Alignment**: Review de PBIs con stakeholders
4. **Risk Assessment**: Finalizar estrategias de mitigation
5. **Progress Tracking**: Setup de dashboard para progress tracking

---

**Document Version**: 1.0  
**Last Updated**: 4 Feb 2026  
**Next Review**: Start of each phase  
**Approval Required**: Technical Lead + Product Owner  

---

> 🎯 **Vision**: Transform SETOI backend into a production-ready, scalable, secure auth-first architecture that eliminates technical debt and enables rapid feature development while maintaining enterprise-grade security and performance standards.