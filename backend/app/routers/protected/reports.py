"""Routers protegidos: Reports (skeleton)."""

from fastapi import APIRouter

router = APIRouter(tags=["reports"])


@router.get("/")
def reports_root():
    return {"ok": True}
