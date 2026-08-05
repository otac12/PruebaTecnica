"""POST/GET /credentials — configuración cifrada de API keys de proveedores de IA.

POST acepta la key sola: si no se manda 'provider', se auto-detecta por el
formato de la key (sk-ant- -> anthropic, AIza -> google, sk-/sk-proj-/sk-svcacct- -> openai).
"""
from fastapi import APIRouter, Depends, HTTPException

from app.config import SUPPORTED_PROVIDERS
from app.models import CredencialConfigurada, CredencialEstado, CredencialRequest
from app.security.auth import require_admin_token
from app.services import credentials_service
from app.services.credentials_service import ProveedorNoDetectado

router = APIRouter(tags=["credentials"])


@router.post("/credentials", response_model=CredencialConfigurada, dependencies=[Depends(require_admin_token)])
def configurar_credencial(payload: CredencialRequest) -> CredencialConfigurada:
    try:
        provider, auto_detectado = credentials_service.set_credential(payload.api_key, payload.provider)
    except ProveedorNoDetectado as exc:
        raise HTTPException(400, str(exc)) from exc
    return CredencialConfigurada(provider=provider, auto_detectado=auto_detectado)


@router.get("/credentials", response_model=list[CredencialEstado])
def estado_credenciales() -> list[CredencialEstado]:
    status = credentials_service.configured_status()
    return [
        CredencialEstado(provider=provider, configurado=status[provider])
        for provider in SUPPORTED_PROVIDERS
    ]
