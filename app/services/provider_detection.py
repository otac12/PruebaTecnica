"""Detecta automáticamente a qué proveedor pertenece una API key, por su formato.

Así el usuario solo pega la key en POST /credentials sin tener que decir de
antemano "esto es Anthropic" o "esto es OpenAI" — el sistema la reconoce y
configura el proveedor correcto.
"""
from app.config import SUPPORTED_PROVIDERS

# Prefijos conocidos, en orden de especificidad (revisar los más específicos primero).
_PREFIJOS_POR_PROVEEDOR = (
    ("anthropic", ("sk-ant-",)),
    ("google", ("AIza",)),
    # OpenAI: keys de usuario ("sk-proj-"), de cuenta de servicio ("sk-svcacct-")
    # y el formato legado genérico ("sk-") — se revisa al final por ser el más amplio.
    ("openai", ("sk-proj-", "sk-svcacct-", "sk-org-", "sk-")),
)


def detectar_proveedor(api_key: str) -> str | None:
    key = api_key.strip()
    for provider, prefijos in _PREFIJOS_POR_PROVEEDOR:
        if any(key.startswith(prefijo) for prefijo in prefijos):
            assert provider in SUPPORTED_PROVIDERS
            return provider
    return None
