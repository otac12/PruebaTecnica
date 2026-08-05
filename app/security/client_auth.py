"""Autenticación de clientes de negocio para /extract, /extractions, /benchmark.

Distinta de require_admin_token (que es para administrar el servicio mismo:
credenciales, prompts, clientes). Esta protege los endpoints que consumen IA
y por lo tanto generan costo — cualquiera con una X-Client-Key válida puede
usarlos, y cada request queda atribuido a ese cliente para trazabilidad de gasto.
"""
from fastapi import Header, HTTPException, status

from app.services.client_service import resolve_client


def require_client_key(x_client_key: str = Header(default="")) -> str:
    cliente = resolve_client(x_client_key)
    if cliente is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Client-Key inválida, ausente o revocada. Pide una con POST /clients (admin).",
        )
    return cliente
