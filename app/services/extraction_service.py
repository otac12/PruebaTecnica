"""Orquesta: obtener documento -> llamar al LLM -> validar -> persistir.

Cualquier falla (credencial no configurada, timeout/error del proveedor,
respuesta no estructurada) se captura y se persiste como estado 'error' —
nunca tumba el request completo, cada documento se procesa de forma aislada.
"""
from app import db
from app.config import DEFAULT_PROMPT_VERSION, TOKEN_PRICING_USD_PER_MILLION
from app.models import EstadoExtraccion
from app.providers.factory import CredencialNoConfigurada, get_provider
from app.providers.langchain_provider import RespuestaNoEstructurada, TransientProviderError
from app.services.validation import validar
from app.utils.documents import DocumentoInvalido, fetch_url, validar_mime_type, validar_tamano


def _costo_estimado_usd(provider_name: str, tokens_entrada: int | None, tokens_salida: int | None) -> float | None:
    precios = TOKEN_PRICING_USD_PER_MILLION.get(provider_name)
    if not precios or tokens_entrada is None or tokens_salida is None:
        return None
    return (tokens_entrada / 1_000_000) * precios["input"] + (tokens_salida / 1_000_000) * precios["output"]


def _registrar_error(provider_name: str, prompt_version: str, motivo: str, cliente: str | None) -> dict:
    extraction_id = db.insert_extraction(
        proveedor_ia=provider_name,
        prompt_version=prompt_version,
        estado=EstadoExtraccion.ERROR.value,
        razones=[motivo],
        data={},
        tokens_entrada=None,
        tokens_salida=None,
        costo_estimado_usd=None,
        tiempo_segundos=None,
        cliente=cliente,
    )
    return db.get_extraction(extraction_id)


def procesar_extraccion(
    document_bytes: bytes,
    mime_type: str,
    provider_name: str,
    prompt_version: str | None = None,
    model: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
    cliente: str | None = None,
) -> dict:
    prompt_version = prompt_version or DEFAULT_PROMPT_VERSION

    try:
        validar_mime_type(mime_type)
        validar_tamano(len(document_bytes))
    except DocumentoInvalido as exc:
        return _registrar_error(provider_name, prompt_version, str(exc), cliente)

    try:
        provider = get_provider(provider_name, model=model, max_tokens=max_tokens, temperature=temperature)
        outcome = provider.extract(document_bytes, mime_type, prompt_version)
    except CredencialNoConfigurada as exc:
        return _registrar_error(provider_name, prompt_version, str(exc), cliente)
    except TransientProviderError as exc:
        return _registrar_error(provider_name, prompt_version, f"error/timeout del proveedor: {exc}", cliente)
    except RespuestaNoEstructurada as exc:
        return _registrar_error(provider_name, prompt_version, str(exc), cliente)

    estado, razones = validar(outcome.resultado)
    costo = _costo_estimado_usd(provider_name, outcome.tokens_entrada, outcome.tokens_salida)

    extraction_id = db.insert_extraction(
        proveedor_ia=provider_name,
        prompt_version=prompt_version,
        estado=estado.value,
        razones=razones,
        data=outcome.resultado.model_dump(),
        tokens_entrada=outcome.tokens_entrada,
        tokens_salida=outcome.tokens_salida,
        costo_estimado_usd=costo,
        tiempo_segundos=outcome.tiempo_segundos,
        modelo_usado=outcome.modelo_usado,
        max_tokens_usado=outcome.max_tokens_usado,
        temperature_usada=outcome.temperature_usada,
        cliente=cliente,
    )
    return db.get_extraction(extraction_id)


def procesar_extraccion_desde_url(
    url: str,
    provider_name: str,
    prompt_version: str | None = None,
    model: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
    cliente: str | None = None,
) -> dict:
    prompt_version = prompt_version or DEFAULT_PROMPT_VERSION
    try:
        document_bytes, mime_type = fetch_url(url)
    except DocumentoInvalido as exc:
        return _registrar_error(provider_name, prompt_version, str(exc), cliente)
    return procesar_extraccion(
        document_bytes, mime_type, provider_name, prompt_version, model, max_tokens, temperature, cliente
    )
