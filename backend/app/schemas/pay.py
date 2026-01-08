from typing import Optional

from pydantic import BaseModel


class PagoReq(BaseModel):
    propina: float
    metodo_pago: str
    factura_electronica: bool
    cliente_doc: str | None = None
    cliente_nombre: str | None = None
    cliente_email: str | None = None
    cliente_tel: str | None = None
