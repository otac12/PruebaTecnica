"""Pruebas de conectividad REAL contra cada proveedor de IA.

Sin mocks: si la variable de entorno con la API key del proveedor está presente,
la prueba configura esa credencial (cifrada) y hace una llamada real mínima para
confirmar que sí hay comunicación. Si la key no está, se skippea explícitamente
en vez de simular una respuesta — así nunca se aparenta que algo funciona cuando
no se pudo probar.
"""
import os

import pytest

from app.providers import factory
from tests.fixtures.recibos import recibo_consistente_png
from tests.conftest import set_provider_credential_from_env

_ENV_VAR_BY_PROVIDER = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "google": "GOOGLE_API_KEY",
}


@pytest.mark.parametrize("provider_name,env_var", list(_ENV_VAR_BY_PROVIDER.items()))
def test_conectividad_real_con_proveedor(provider_name, env_var):
    if not set_provider_credential_from_env(provider_name, env_var):
        pytest.skip(f"{provider_name}: credencial no configurada ({env_var} ausente en el entorno)")

    provider = factory.get_provider(provider_name)
    outcome = provider.extract(recibo_consistente_png(), "image/png", "v1")

    assert outcome.resultado is not None
    assert outcome.tiempo_segundos > 0
    # Se reporta (no se asume) si el proveedor sí regresó métricas de tokens.
    print(
        f"[{provider_name}] tokens_entrada={outcome.tokens_entrada} "
        f"tokens_salida={outcome.tokens_salida} tiempo={outcome.tiempo_segundos:.2f}s"
    )
