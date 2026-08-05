"""Resuelve qué proveedor de IA usar, según credenciales realmente configuradas."""
from app.config import SUPPORTED_PROVIDERS
from app.providers.base import LLMProvider
from app.providers.langchain_provider import LangChainProvider
from app.services import credentials_service


class CredencialNoConfigurada(RuntimeError):
    pass


def get_provider(
    name: str,
    model: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> LLMProvider:
    if name not in SUPPORTED_PROVIDERS:
        raise ValueError(f"provider debe ser uno de {SUPPORTED_PROVIDERS}")
    api_key = credentials_service.get_decrypted_credential(name)
    if api_key is None:
        raise CredencialNoConfigurada(
            f"'{name}': credencial no configurada. Configúrala con POST /credentials antes de usarlo."
        )
    return LangChainProvider(
        name=name, api_key=api_key, model=model, max_tokens=max_tokens, temperature=temperature
    )


def list_available_providers() -> list[str]:
    return [p for p in SUPPORTED_PROVIDERS if credentials_service.is_configured(p)]


def list_unavailable_providers() -> list[str]:
    return [p for p in SUPPORTED_PROVIDERS if not credentials_service.is_configured(p)]
