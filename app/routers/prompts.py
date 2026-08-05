"""GET/POST/DELETE /prompts — editar o crear versiones de prompt sin tocar código.

Un override guardado aquí tiene prioridad sobre el archivo estático en
app/prompts/*.txt. Protegido con ADMIN_TOKEN porque cambia el comportamiento
(y el costo) de las extracciones.
"""
from fastapi import APIRouter, Depends, HTTPException

from app.models import PromptInfo, PromptRequest
from app.security.auth import require_admin_token
from app.services import prompt_service

router = APIRouter(tags=["prompts"])


@router.get("/prompts", response_model=list[PromptInfo])
def listar_prompts() -> list[PromptInfo]:
    return [PromptInfo(**p) for p in prompt_service.list_prompts()]


@router.post("/prompts", status_code=204, dependencies=[Depends(require_admin_token)])
def crear_o_editar_prompt(payload: PromptRequest) -> None:
    try:
        prompt_service.set_prompt(payload.version, payload.contenido)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.delete("/prompts/{version}", dependencies=[Depends(require_admin_token)])
def borrar_override_prompt(version: str) -> dict:
    borrado = prompt_service.delete_prompt_override(version)
    return {"version": version, "override_borrado": borrado}
