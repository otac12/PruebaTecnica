"""POST /extract — recibe un documento (archivo o URL) y devuelve la extracción.

model/max_tokens/temperature son opcionales: si se omiten, se usan los defaults
de app/config.py (LLM_MAX_TOKENS, LLM_TEMPERATURE, y el modelo default del proveedor).
"""
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import DEFAULT_PROMPT_VERSION, SUPPORTED_PROVIDERS
from app.models import ExtraccionResponse
from app.services import extraction_service

router = APIRouter(tags=["extract"])


@router.post("/extract", response_model=ExtraccionResponse)
async def extraer(
    file: UploadFile | None = File(default=None),
    url: str | None = Form(default=None),
    provider: str = Form(default="anthropic"),
    prompt_version: str = Form(default=DEFAULT_PROMPT_VERSION),
    model: str | None = Form(default=None),
    max_tokens: int | None = Form(default=None),
    temperature: float | None = Form(default=None),
) -> ExtraccionResponse:
    if provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(400, f"provider debe ser uno de {SUPPORTED_PROVIDERS}")
    if bool(file) == bool(url):
        raise HTTPException(400, "Envía exactamente uno: un archivo ('file') o una 'url', no ambos ni ninguno.")

    if file is not None:
        content = await file.read()
        mime_type = file.content_type or "application/octet-stream"
        row = extraction_service.procesar_extraccion(
            content, mime_type, provider, prompt_version, model, max_tokens, temperature
        )
    else:
        row = extraction_service.procesar_extraccion_desde_url(
            url, provider, prompt_version, model, max_tokens, temperature
        )

    return ExtraccionResponse.from_row(row)
