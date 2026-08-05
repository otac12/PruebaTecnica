"""'Laboratorio': corre un set fijo de documentos contra cada proveedor disponible
y compara tokens, costo estimado, tiempo y tasa de validación OK — para poder
explicar qué influye en costo/calidad/tiempo (defensa del take-home)."""
from app.config import DEFAULT_PROMPT_VERSION, TOKEN_PRICING_USD_PER_MILLION
from app.prompts.registry import PromptVersionDesconocida
from app.providers.factory import get_provider, list_available_providers, list_unavailable_providers
from app.providers.langchain_provider import RespuestaNoEstructurada, TransientProviderError
from app.services import prompt_service
from app.services.validation import validar
from app.utils.sample_documents import set_benchmark


def _costo_estimado_usd(provider_name: str, tokens_entrada: int | None, tokens_salida: int | None) -> float | None:
    precios = TOKEN_PRICING_USD_PER_MILLION.get(provider_name)
    if not precios or tokens_entrada is None or tokens_salida is None:
        return None
    return (tokens_entrada / 1_000_000) * precios["input"] + (tokens_salida / 1_000_000) * precios["output"]


def _correr_documento(
    provider, provider_name: str, nombre_doc: str, doc_bytes: bytes, mime_type: str, prompt_version: str
) -> dict:
    try:
        outcome = provider.extract(doc_bytes, mime_type, prompt_version)
    except (TransientProviderError, RespuestaNoEstructurada) as exc:
        return {
            "documento": nombre_doc,
            "estado": "error",
            "razones": [str(exc)],
            "tokens_entrada": None,
            "tokens_salida": None,
            "costo_estimado_usd": None,
            "tiempo_segundos": None,
        }

    estado, razones = validar(outcome.resultado)
    return {
        "documento": nombre_doc,
        "estado": estado.value,
        "razones": razones,
        "tokens_entrada": outcome.tokens_entrada,
        "tokens_salida": outcome.tokens_salida,
        "costo_estimado_usd": _costo_estimado_usd(provider_name, outcome.tokens_entrada, outcome.tokens_salida),
        "tiempo_segundos": outcome.tiempo_segundos,
        "modelo_usado": outcome.modelo_usado,
        "max_tokens_usado": outcome.max_tokens_usado,
        "temperature_usada": outcome.temperature_usada,
    }


def _resumir(provider_name: str, prompt_version: str, corridas: list[dict]) -> dict:
    tokens_entrada = [c["tokens_entrada"] for c in corridas if c["tokens_entrada"] is not None]
    tokens_salida = [c["tokens_salida"] for c in corridas if c["tokens_salida"] is not None]
    tiempos = [c["tiempo_segundos"] for c in corridas if c["tiempo_segundos"] is not None]
    costos = [c["costo_estimado_usd"] for c in corridas if c["costo_estimado_usd"] is not None]
    ok_count = sum(1 for c in corridas if c["estado"] == "ok")

    return {
        "provider": provider_name,
        "prompt_version": prompt_version,
        "documentos_procesados": len(corridas),
        "tasa_ok": (ok_count / len(corridas)) if corridas else 0.0,
        "tokens_entrada_total": sum(tokens_entrada) if tokens_entrada else None,
        "tokens_salida_total": sum(tokens_salida) if tokens_salida else None,
        "costo_total_estimado_usd": sum(costos) if costos else None,
        "tiempo_promedio_segundos": (sum(tiempos) / len(tiempos)) if tiempos else None,
        "detalle_por_documento": corridas,
    }


def ejecutar_benchmark(
    providers: list[str] | None = None,
    prompt_version: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
    modelos: dict[str, str] | None = None,
) -> dict:
    prompt_version = prompt_version or DEFAULT_PROMPT_VERSION
    versiones_conocidas = {p["version"] for p in prompt_service.list_prompts()}
    if prompt_version not in versiones_conocidas:
        raise PromptVersionDesconocida(
            f"prompt_version '{prompt_version}' no existe. Disponibles: {sorted(versiones_conocidas)}"
        )

    disponibles = set(list_available_providers())
    solicitados = providers if providers else list(disponibles)
    a_ejecutar = [p for p in solicitados if p in disponibles]
    omitidos = sorted(set(solicitados) - disponibles) if providers else list_unavailable_providers()

    modelos = modelos or {}
    documentos = set_benchmark()
    resultados = []
    for provider_name in a_ejecutar:
        provider = get_provider(
            provider_name,
            model=modelos.get(provider_name),
            max_tokens=max_tokens,
            temperature=temperature,
        )
        corridas = [
            _correr_documento(provider, provider_name, nombre_doc, doc_bytes, mime_type, prompt_version)
            for nombre_doc, doc_bytes, mime_type in documentos
        ]
        resultados.append(_resumir(provider_name, prompt_version, corridas))

    return {
        "prompt_version": prompt_version,
        "providers_evaluados": resultados,
        "providers_omitidos": [
            {"provider": p, "motivo": "credencial no configurada"} for p in omitidos
        ],
    }
