"""Autenticación simple de administrador para endpoints sensibles (/credentials)."""
import hmac

from fastapi import Header, HTTPException, status

from app.config import ADMIN_TOKEN


def require_admin_token(x_admin_token: str = Header(default="")) -> None:
    if not ADMIN_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ADMIN_TOKEN no está configurado en el servidor; no se puede administrar /credentials.",
        )
    if not x_admin_token or not hmac.compare_digest(x_admin_token, ADMIN_TOKEN):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Admin-Token inválido o ausente.",
        )
