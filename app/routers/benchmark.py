"""POST /benchmark — el 'laboratorio' que compara proveedores/prompts en tokens, costo y tiempo.

Protegido con ADMIN_TOKEN (no con X-Client-Key): es una herramienta operativa
de decisión ("qué proveedor/modelo/prompt conviene usar"), no un endpoint de
negocio de cara al cliente final — pero también hace llamadas reales que
cuestan dinero, así que no puede quedar abierto.
"""
from fastapi import APIRouter, Depends, HTTPException

from app.models import BenchmarkRequest
from app.prompts.registry import PromptVersionDesconocida
from app.security.auth import require_admin_token
from app.services import benchmark_service

router = APIRouter(tags=["benchmark"], dependencies=[Depends(require_admin_token)])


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
