"""Routers protegidos: Reports (skeleton)."""

# DEPRECADO: LÓGICA TRASLADADA AL EDGE FUNCTION reports-generator EN supabase/functions/reports-generator/
# Este router será eliminado en versión futura. Usar /api/reports/* en su lugar.
# Migración: reports generation → reports-generator Edge Function + billing reports integration
# Fecha deprecación: Febrero 2026
# Fecha eliminación planned: Abril 2026

from fastapi import APIRouter

router = APIRouter(tags=["reports"])


@router.get("/")
def reports_root():
    return {"ok": True}
