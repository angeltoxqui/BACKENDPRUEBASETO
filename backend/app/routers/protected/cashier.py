"""Routers protegidos: Cashier (skeleton)."""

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
