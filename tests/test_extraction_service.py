import pytest

from app.config import MAX_DOCUMENT_BYTES
from app.models import EstadoExtraccion
from app.services import extraction_service
from tests.conftest import set_provider_credential_from_env
from tests.fixtures.recibos import recibo_consistente_png, recibo_inconsistente_png


def test_sin_credencial_configurada_persiste_estado_error():
    resultado = extraction_service.procesar_extraccion(
        document_bytes=recibo_consistente_png(),
        mime_type="image/png",
        provider_name="openai",
    )
    assert resultado["estado"] == EstadoExtraccion.ERROR.value
    assert "credencial no configurada" in resultado["razones"][0]


def test_mime_type_no_soportado_persiste_estado_error():
    resultado = extraction_service.procesar_extraccion(
        document_bytes=b"esto no es un documento soportado",
        mime_type="text/plain",
        provider_name="anthropic",
    )
    assert resultado["estado"] == EstadoExtraccion.ERROR.value


def test_documento_demasiado_grande_persiste_estado_error():
    documento_sobredimensionado = b"0" * (MAX_DOCUMENT_BYTES + 1)
    resultado = extraction_service.procesar_extraccion(
        document_bytes=documento_sobredimensionado,
        mime_type="image/png",
        provider_name="anthropic",
    )
    assert resultado["estado"] == EstadoExtraccion.ERROR.value
    assert "excede el límite" in resultado["razones"][0]


def test_extraccion_real_con_anthropic_configurado():
    if not set_provider_credential_from_env("anthropic", "ANTHROPIC_API_KEY"):
        pytest.skip("anthropic: credencial no configurada (ANTHROPIC_API_KEY ausente en el entorno)")

    resultado = extraction_service.procesar_extraccion(
        document_bytes=recibo_consistente_png(),
        mime_type="image/png",
        provider_name="anthropic",
    )
    assert resultado["estado"] in (EstadoExtraccion.OK.value, EstadoExtraccion.REVISAR.value)
    assert resultado["proveedor_ia"] == "anthropic"
    assert resultado["tiempo_segundos"] is not None


def test_extraccion_real_inconsistente_queda_en_revisar_no_ok():
    if not set_provider_credential_from_env("anthropic", "ANTHROPIC_API_KEY"):
        pytest.skip("anthropic: credencial no configurada (ANTHROPIC_API_KEY ausente en el entorno)")

    resultado = extraction_service.procesar_extraccion(
        document_bytes=recibo_inconsistente_png(),
        mime_type="image/png",
        provider_name="anthropic",
    )
    assert resultado["estado"] != EstadoExtraccion.OK.value
