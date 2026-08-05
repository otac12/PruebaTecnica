"""POST /benchmark — el 'laboratorio' que compara proveedores/prompts en tokens, costo y tiempo."""
from fastapi import APIRouter, HTTPException

from app.models import BenchmarkRequest
from app.prompts.registry import PromptVersionDesconocida
from app.services import benchmark_service

router = APIRouter(tags=["benchmark"])


@router.post("/benchmark")
def ejecutar_benchmark(payload: BenchmarkRequest = BenchmarkRequest()) -> dict:
    try:
        return benchmark_service.ejecutar_benchmark(
            providers=payload.providers,
            prompt_version=payload.prompt_version,
            max_tokens=payload.max_tokens,
            temperature=payload.temperature,
            modelos=payload.modelos,
        )
    except PromptVersionDesconocida as exc:
        raise HTTPException(400, str(exc)) from exc
