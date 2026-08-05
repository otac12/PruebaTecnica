"""Implementación única, parametrizada por proveedor, usando LangChain.

Mismo código para Anthropic/OpenAI/Google: solo cambia model_provider/model/api_key.
El input multimodal usa los "content blocks" estándar de langchain-core
(type=image|file, source_type=base64), que cada integración traduce al formato
nativo del proveedor.
"""
import base64
import time

from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import (
    DEFAULT_MAX_TOKENS,
    DEFAULT_TEMPERATURE,
    LLM_MAX_RETRIES,
    LLM_TIMEOUT_SECONDS,
    PROVIDER_MODELS,
)
from app.models import ExtraccionResult
from app.providers.base import ExtractionOutcome, LLMProvider
from app.services.prompt_service import get_prompt

_MODEL_PROVIDER_MAP = {
    "anthropic": "anthropic",
    "openai": "openai",
    "google": "google_genai",
}


class TransientProviderError(RuntimeError):
    """Error recuperable del proveedor (timeout, 5xx, rate limit) — sí se reintenta."""


class RespuestaNoEstructurada(RuntimeError):
    """El LLM respondió pero no en la estructura solicitada — NO se reintenta ni se inventa un valor."""


def _content_block(document_bytes: bytes, mime_type: str) -> dict:
    block_type = "image" if mime_type.startswith("image/") else "file"
    block = {
        "type": block_type,
        "source_type": "base64",
        "data": base64.b64encode(document_bytes).decode("ascii"),
        "mime_type": mime_type,
    }
    if block_type == "file":
        # OpenAI recomienda mandar filename para blocks de archivo; sin esto emite un warning.
        extension = mime_type.split("/")[-1] or "pdf"
        block["filename"] = f"documento.{extension}"
    return block


class LangChainProvider(LLMProvider):
    def __init__(
        self,
        name: str,
        api_key: str,
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ):
        if name not in _MODEL_PROVIDER_MAP:
            raise ValueError(f"Proveedor desconocido: {name}")
        self.name = name
        self.model = model or PROVIDER_MODELS[name]
        self.max_tokens = max_tokens if max_tokens is not None else DEFAULT_MAX_TOKENS
        self.temperature = temperature if temperature is not None else DEFAULT_TEMPERATURE

        extra_kwargs = {}
        if name == "openai":
            # La API de Chat Completions de OpenAI exige subir el PDF y referenciarlo
            # por file_id; no acepta el archivo embebido en base64 (file_data) como sí
            # hacen Anthropic/Google. La Responses API de OpenAI sí soporta file_data
            # inline, así que la activamos solo para este proveedor.
            extra_kwargs["use_responses_api"] = True

        self._structured_chat = init_chat_model(
            self.model,
            model_provider=_MODEL_PROVIDER_MAP[name],
            api_key=api_key,
            timeout=LLM_TIMEOUT_SECONDS,
            max_retries=0,  # los reintentos los controla este módulo (tenacity), no la librería
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            **extra_kwargs,
        ).with_structured_output(ExtraccionResult, include_raw=True)

    @retry(
        reraise=True,
        stop=stop_after_attempt(LLM_MAX_RETRIES + 1),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type(TransientProviderError),
    )
    def _invoke(self, message: HumanMessage) -> dict:
        try:
            return self._structured_chat.invoke([message])
        except Exception as exc:  # llamada de red al proveedor: se trata como transitoria
            raise TransientProviderError(f"{self.name}: {exc}") from exc

    def extract(self, document_bytes: bytes, mime_type: str, prompt_version: str) -> ExtractionOutcome:
        prompt_text = get_prompt(prompt_version)
        message = HumanMessage(
            content=[
                {"type": "text", "text": prompt_text},
                _content_block(document_bytes, mime_type),
            ]
        )

        start = time.monotonic()
        raw = self._invoke(message)
        elapsed = time.monotonic() - start

        parsed = raw.get("parsed")
        if parsed is None:
            parsing_error = raw.get("parsing_error")
            raise RespuestaNoEstructurada(
                f"{self.name} no devolvió una estructura válida: {parsing_error}"
            )

        ai_message = raw.get("raw")
        usage = getattr(ai_message, "usage_metadata", None) or {}

        return ExtractionOutcome(
            resultado=parsed,
            tokens_entrada=usage.get("input_tokens"),
            tokens_salida=usage.get("output_tokens"),
            tiempo_segundos=elapsed,
            modelo_usado=self.model,
            max_tokens_usado=self.max_tokens,
            temperature_usada=self.temperature,
        )
