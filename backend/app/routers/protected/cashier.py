"""Routers protegidos: Cashier (skeleton)."""

# DEPRECADO: FUNCIONALIDAD INTEGRADA EN orders + billing EN supabase/functions/business-operations/ Y billing-operations/
# Este router será eliminado en versión futura. Funcionalidad distribuida en:
# - Order completion: /api/business/orders
# - Invoice generation: /api/billing/invoices
# - Payment processing: integrated with orders workflow
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

from fastapi import APIRouter

router = APIRouter(tags=["cashier"])


@router.get("/")
def cashier_root():
    return {"ok": True}


@router.post("/open")
def open_session_stub():
    return {"detail": "Not implemented"}


@router.post("/close")
def close_session_stub():
    return {"detail": "Not implemented"}
