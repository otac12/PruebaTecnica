"""Guarda/lee credenciales de proveedores de IA, siempre cifradas en reposo."""
from app import db
from app.config import SUPPORTED_PROVIDERS
from app.security import crypto
from app.services.provider_detection import detectar_proveedor


class ProveedorNoDetectado(ValueError):
    pass


def set_credential(api_key: str, provider: str | None = None) -> tuple[str, bool]:
    """Guarda la credencial cifrada. Si no se especifica provider, se auto-detecta
    por el formato de la key. Devuelve (provider_usado, fue_auto_detectado)."""
    auto_detectado = provider is None
    resolved = provider or detectar_proveedor(api_key)

    if resolved is None:
        raise ProveedorNoDetectado(
            "No se pudo detectar el proveedor a partir del formato de la key. "
            f"Especifica 'provider' explícitamente ({SUPPORTED_PROVIDERS})."
        )
    if resolved not in SUPPORTED_PROVIDERS:
        raise ValueError(f"provider debe ser uno de {SUPPORTED_PROVIDERS}")

    encrypted = crypto.encrypt(api_key)
    db.upsert_credential(resolved, encrypted)
    return resolved, auto_detectado


def get_decrypted_credential(provider: str) -> str | None:
    encrypted = db.get_credential(provider)
    if encrypted is None:
        return None
    return crypto.decrypt(encrypted)


def is_configured(provider: str) -> bool:
    return db.get_credential(provider) is not None


def configured_status() -> dict[str, bool]:
    configured = db.list_configured_providers()
    return {provider: provider in configured for provider in SUPPORTED_PROVIDERS}
