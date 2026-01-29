"""Router de SuperAdmin: gestión de tenants.

Endpoints:
- GET /superadmin/tenants/ - Listar tenants
- POST /superadmin/tenants/ - Crear tenant
- GET /superadmin/tenants/{slug} - Obtener tenant
- PATCH /superadmin/tenants/{slug} - Actualizar tenant
- DELETE /superadmin/tenants/{slug} - Eliminar tenant
- POST /superadmin/tenants/{slug}/init-db - Inicializar DB del tenant
"""

from pathlib import Path
from typing import Annotated

from backend.app.core.security.deps import get_current_superadmin
from backend.app.database import get_master_db
from backend.app.models.base import Base
from backend.app.models.tenant import Tenant
from backend.app.schemas.superadmin import ProvisionStoreReq, ProvisionStoreResp
from backend.app.schemas.tenant import (
    TenantCreate,
    TenantListResp,
    TenantResp,
    TenantUpdate,
)
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# Importar Base y todos los modelos del tenant para crear tablas

router = APIRouter(prefix="/superadmin", tags=["superadmin"])

TENANTS_DB_DIR = Path(__file__).resolve().parents[4] / "tenants_db"


# --- Tenant CRUD ---
@router.get("/tenants/", response_model=list[TenantListResp])
def list_tenants(
    _: Annotated[dict, Depends(get_current_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Listar todos los tenants."""
    return db.query(Tenant).order_by(Tenant.created_at.desc()).all()


@router.post(
    "/tenants/", response_model=TenantResp, status_code=status.HTTP_201_CREATED
)
def create_tenant(
    data: TenantCreate,
    _: Annotated[dict, Depends(get_current_superadmin)],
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
    _: Annotated[dict, Depends(get_current_superadmin)],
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
    _: Annotated[dict, Depends(get_current_superadmin)],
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
    _: Annotated[dict, Depends(get_current_superadmin)],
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
    _: Annotated[dict, Depends(get_current_superadmin)],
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
    }


# --- Provisioning endpoint (RPC fallback to ORM) ---
@router.post(
    "/stores", response_model=ProvisionStoreResp, status_code=status.HTTP_201_CREATED
)
def provision_store(
    data: ProvisionStoreReq,
    claims: Annotated[dict, Depends(get_current_superadmin)],
    db: Session = Depends(get_master_db),
):
    """Provision a new store using `public.create_store_tenant` RPC when available.

    Fallback: if the RPC is not available (local/dev), create a `Tenant` row
    in the master DB so tests and local runs work without Supabase RPC.
    """
    from sqlalchemy import text

    actor_user_id = claims.get("sub")
    admin_name = data.admin_name or claims.get("email") or "superadmin"
    params = {
        "tenant_id": data.tenant_id,
        "store_name": data.name,
        "plan": data.plan,
        "owner_user_id": str(data.owner_user_id),
        "admin_name": admin_name,
        "actor_user_id": actor_user_id,
    }

    from sqlalchemy import exc as sa_exc
    import logging

    try:
        # Try RPC call first; many deployments provide `public.create_store_tenant`.
        result = db.execute(
            text(
                "SELECT public.create_store_tenant(:tenant_id, :store_name, :plan, :owner_user_id, :admin_name, :actor_user_id)"
            ),
            params,
        )
        row = result.fetchone()
        db.commit()
        if row is not None:
            # RPC may return a record with tenant_schema/tenant_id
            val = row[0]
            return {"tenant_schema": val, "message": "provisioned via rpc"}
    except sa_exc.SQLAlchemyError as e:
        # DB-specific error: rollback and log, then fall back to ORM path
        try:
            db.rollback()
        except Exception:
            pass
        logging.exception("RPC provisioning failed with DB error: %s", e)
    except Exception:
        # Unexpected error: re-raise
        raise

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
