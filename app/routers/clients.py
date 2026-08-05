"""POST/GET/DELETE /clients — administra las API keys que consumen /extract,
/extractions y /benchmark. Protegido con ADMIN_TOKEN (es quién puede generar
gasto en IA, no un secreto de proveedor)."""
from fastapi import APIRouter, Depends, HTTPException

from app.models import ClienteCreado, ClienteInfo, ClienteRequest
from app.security.auth import require_admin_token
from app.services import client_service

router = APIRouter(tags=["clients"], dependencies=[Depends(require_admin_token)])


@router.post("/clients", response_model=ClienteCreado)
def crear_cliente(payload: ClienteRequest) -> ClienteCreado:
    try:
        api_key = client_service.create_client(payload.cliente)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return ClienteCreado(cliente=payload.cliente, api_key=api_key)


@router.get("/clients", response_model=list[ClienteInfo])
def listar_clientes() -> list[ClienteInfo]:
    return [ClienteInfo(**c) for c in client_service.list_clients()]


@router.delete("/clients/{cliente}")
def revocar_cliente(cliente: str) -> dict:
    revocado = client_service.revoke_client(cliente)
    return {"cliente": cliente, "revocado": revocado}
