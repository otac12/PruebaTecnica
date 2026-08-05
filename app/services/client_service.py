"""API keys por cliente para proteger los endpoints de negocio (/extract,
/extractions, /benchmark) y dejar trazabilidad de qué cliente generó qué costo.

Distinto de las credenciales de proveedores de IA: aquí NO hace falta poder
recuperar la key en claro (nunca se reenvía a nadie), así que se guarda su
hash (SHA-256), no cifrada — igual que un password. La key en claro solo se
muestra una vez, al crearla.
"""
import hashlib
import secrets

from app import db

_PREFIJO_KEY = "ck_"


def _hash(api_key: str) -> str:
    return hashlib.sha256(api_key.encode()).hexdigest()


def create_client(cliente: str) -> str:
    """Crea (o agrega otra key para) un cliente. Devuelve la key en claro —
    es la única vez que se puede ver, no se persiste en claro en ningún lado."""
    if not cliente or not cliente.strip():
        raise ValueError("cliente no puede estar vacío")
    api_key = _PREFIJO_KEY + secrets.token_urlsafe(32)
    db.insert_client_key(_hash(api_key), cliente.strip())
    return api_key


def resolve_client(api_key: str) -> str | None:
    """Devuelve el nombre del cliente si la key es válida y está activa, o None."""
    if not api_key:
        return None
    return db.get_active_client_by_key_hash(_hash(api_key))


def list_clients() -> list[dict]:
    return db.list_clients()


def revoke_client(cliente: str) -> bool:
    return db.revoke_client(cliente) > 0
