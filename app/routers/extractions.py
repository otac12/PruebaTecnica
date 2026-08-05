"""GET /extractions — lista lo procesado con su estado (ok/revisar/error).

Protegido con X-Client-Key: cada cliente ve solo SUS propias extracciones
(aislamiento básico multi-tenant), no las de todos — coherente con que cada
una quedó atribuida a un cliente en /extract.
"""
from fastapi import APIRouter, Depends

from app import db
from app.models import ExtraccionResponse
from app.security.client_auth import require_client_key

router = APIRouter(tags=["extractions"])


@router.get("/extractions", response_model=list[ExtraccionResponse])
def listar_extracciones(cliente: str = Depends(require_client_key)) -> list[ExtraccionResponse]:
    return [ExtraccionResponse.from_row(row) for row in db.list_extractions(cliente=cliente)]
