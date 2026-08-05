"""GET /extractions — lista lo procesado con su estado (ok/revisar/error)."""
from fastapi import APIRouter

from app import db
from app.models import ExtraccionResponse

router = APIRouter(tags=["extractions"])


@router.get("/extractions", response_model=list[ExtraccionResponse])
def listar_extracciones() -> list[ExtraccionResponse]:
    return [ExtraccionResponse.from_row(row) for row in db.list_extractions()]
