"""Router de SuperAdmin: autenticación y gestión de tenants.

Endpoints:
- POST /superadmin/auth/login - Login de superadmin
- GET /superadmin/tenants/ - Listar tenants
- POST /superadmin/tenants/ - Crear tenant
- GET /superadmin/tenants/{slug} - Obtener tenant
- PATCH /superadmin/tenants/{slug} - Actualizar tenant
- DELETE /superadmin/tenants/{slug} - Eliminar tenant
- POST /superadmin/tenants/{slug}/init-db - Inicializar DB del tenant
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

import jwt
import os
from app.database import get_master_db
from app.models.base import Base
from app.models.superadmin import SuperAdmin
from app.models.tenant import Tenant
from app.schemas.superadmin import SuperAdminLoginReq, SuperAdminLoginResp
from app.schemas.tenant import TenantCreate, TenantListResp, TenantResp, TenantUpdate
from app.schemas.superadmin import ProvisionStoreReq, ProvisionStoreResp
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# Importar Base y todos los modelos del tenant para crear tablas

router = APIRouter(prefix="/superadmin", tags=["superadmin"])
security = HTTPBearer()

TENANTS_DB_DIR = Path(__file__).resolve().parents[4] / "tenants_db"


# --- Utilidades de seguridad ---
def hash_password(password: str) -> str:
    """Hash simple para dev. En prod usar bcrypt/argon2."""
    import hashlib

    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain: str, hashed: str) -> bool:
    """Verificar password hasheado."""
    return hash_password(plain) == hashed


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Crear JWT token."""
    from app.core.config import get_settings as _get_settings

    settings = _get_settings()
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=30))
    to_encode.update({"exp": expire, "is_superadmin": True})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    """Decodificar y validar JWT."""
    try:
        from app.core.config import get_settings as _get_settings

        settings = _get_settings()
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        if not payload.get("is_superadmin"):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No es superadmin")
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token expirado")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")


# --- Dependency: verificar superadmin ---
def verify_superadmin(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> dict:
    """Dependency que valida token de superadmin."""
    return decode_token(credentials.credentials)


# --- Auth endpoints ---
@router.post("/auth/login", response_model=SuperAdminLoginResp)
def superadmin_login(req: SuperAdminLoginReq, db: Session = Depends(get_master_db)):
    """Login de superadmin.

    Primero intenta con credenciales de .env (SUPER_ADMIN_USER/PASSWORD).
    Si no coincide, busca en la tabla superadmins.
    """
    # 1. Verificar credenciales de .env (superadmin "root")
    # Leer credenciales desde settings si están disponibles; si no, fallback a
    # las variables de entorno directas. Esto protege contra problemas de
    # orden de importación durante los tests (p. ej. settings cacheado antes
    # de que conftest establezca vars de entorno).
    from app.core.config import get_settings as _get_settings

    settings = _get_settings()
    env_user = getattr(settings, "SUPER_ADMIN_USER", None) or os.environ.get(
        "SUPER_ADMIN_USER"
    )
    env_pass = getattr(settings, "SUPER_ADMIN_PASSWORD", None) or os.environ.get(
        "SUPER_ADMIN_PASSWORD"
    )

    if env_user and env_pass and req.username == env_user and req.password == env_pass:
        token = create_access_token({"sub": req.username, "type": "env_superadmin"})
        return SuperAdminLoginResp(access_token=token, username=req.username)

    # 2. Buscar en tabla superadmins
    superadmin = (
        db.query(SuperAdmin).filter(SuperAdmin.username == req.username).first()
    )
    if not superadmin or not verify_password(req.password, superadmin.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciales inválidas")

    if not superadmin.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cuenta desactivada")

    token = create_access_token({"sub": superadmin.username, "id": superadmin.id})
    return SuperAdminLoginResp(access_token=token, username=superadmin.username)


# --- Tenant CRUD ---
@router.get("/tenants/", response_model=list[TenantListResp])
def list_tenants(
    _: Annotated[dict, Depends(verify_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Listar todos los tenants."""
    return db.query(Tenant).order_by(Tenant.created_at.desc()).all()


@router.post(
    "/tenants/", response_model=TenantResp, status_code=status.HTTP_201_CREATED
)
def create_tenant(
    data: TenantCreate,
    _: Annotated[dict, Depends(verify_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Crear un nuevo tenant (negocio).

    Si no se provee db_url, se genera automáticamente un SQLite en tenants_db/.
    """
    # Verificar slug único
    if db.query(Tenant).filter(Tenant.slug == data.slug).first():
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"Slug '{data.slug}' ya existe"
        )

    # Generar db_url si no se provee
    db_url = data.db_url
    if not db_url:
        TENANTS_DB_DIR.mkdir(parents=True, exist_ok=True)
        db_path = TENANTS_DB_DIR / f"{data.slug}.db"
        db_url = f"sqlite:///{db_path.as_posix()}"

    tenant = Tenant(
        slug=data.slug,
        nombre=data.nombre,
        db_url=db_url,
        plan=data.plan,
        email=data.email,
        telefono=data.telefono,
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


@router.get("/tenants/{slug}", response_model=TenantResp)
def get_tenant(
    slug: str,
    _: Annotated[dict, Depends(verify_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Obtener un tenant por slug."""
    tenant = db.query(Tenant).filter(Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant no encontrado")
    return tenant


@router.patch("/tenants/{slug}", response_model=TenantResp)
def update_tenant(
    slug: str,
    data: TenantUpdate,
    _: Annotated[dict, Depends(verify_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Actualizar un tenant."""
    tenant = db.query(Tenant).filter(Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant no encontrado")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(tenant, key, value)

    db.commit()
    db.refresh(tenant)
    return tenant


@router.delete("/tenants/{slug}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tenant(
    slug: str,
    _: Annotated[dict, Depends(verify_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Eliminar un tenant (soft delete: is_active=False)."""
    tenant = db.query(Tenant).filter(Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant no encontrado")

    # Soft delete
    tenant.is_active = False
    db.commit()
    return None


@router.post("/tenants/{slug}/init-db")
def init_tenant_db(
    slug: str,
    _: Annotated[dict, Depends(verify_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Inicializar la DB del tenant (crear todas las tablas).

    Esto crea las tablas de usuarios, productos, mesas, órdenes, etc.
    en la base de datos del tenant.
    """
    tenant = db.query(Tenant).filter(Tenant.slug == slug).first()
    if not tenant:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant no encontrado")

    # Crear engine para el tenant
    connect_args = {}
    if tenant.db_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}

    tenant_engine = create_engine(tenant.db_url, connect_args=connect_args)

    # Crear todas las tablas del modelo
    Base.metadata.create_all(bind=tenant_engine)

    return {
        "ok": True,
        "message": f"DB inicializada para tenant '{slug}'",
        "db_url": tenant.db_url,
    }


# --- Provisioning endpoint (RPC fallback to ORM) ---
@router.post(
    "/stores", response_model=ProvisionStoreResp, status_code=status.HTTP_201_CREATED
)
def provision_store(
    data: ProvisionStoreReq,
    _: Annotated[dict, Depends(verify_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Provision a new store using `public.create_store_tenant` RPC when available.

    Fallback: if the RPC is not available (local/dev), create a `Tenant` row
    in the master DB so tests and local runs work without Supabase RPC.
    """
    from sqlalchemy import text

    params = {"name": data.name, "plan": data.plan, "owner_email": data.owner_email}

    try:
        # Try RPC call first; many deployments provide `public.create_store_tenant`.
        result = db.execute(
            text("SELECT public.create_store_tenant(:name, :plan, :owner_email)"),
            params,
        )
        db.commit()
        row = result.fetchone()
        if row is not None:
            # RPC may return a record with tenant_schema/tenant_id
            val = row[0]
            return {"tenant_schema": val, "message": "provisioned via rpc"}
    except Exception:
        # Fall through to ORM fallback
        pass

    # Fallback: create a Tenant via ORM in master DB
    slug = data.name.strip().lower().replace(" ", "-")
    # Ensure uniqueness by appending timestamp if needed
    existing = db.query(Tenant).filter(Tenant.slug == slug).first()
    if existing:
        import time

        slug = f"{slug}-{int(time.time())}"

    # Generate a sqlite db_url for the tenant (same logic as create_tenant)
    TENANTS_DB_DIR.mkdir(parents=True, exist_ok=True)
    db_path = TENANTS_DB_DIR / f"{slug}.db"
    db_url_generated = f"sqlite:///{db_path.as_posix()}"

    tenant = Tenant(
        slug=slug,
        nombre=data.name,
        db_url=db_url_generated,
        plan=data.plan,
        email=data.owner_email,
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    return ProvisionStoreResp(
        tenant_schema=None,
        tenant_id=str(tenant.id),
        slug=tenant.slug,
        message="provisioned via fallback: tenant row created",
    )
