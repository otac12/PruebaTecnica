"""Prompts editables en caliente: un override guardado en SQLite (vía POST /prompts)
tiene prioridad sobre el archivo estático en app/prompts/*.txt. Así se puede crear
o modificar una versión de prompt sin tocar código ni redesplegar nada.
"""
from app import db
from app.prompts import registry as file_registry
from app.prompts.registry import PromptVersionDesconocida


def get_prompt(version: str) -> str:
    override = db.get_prompt_override(version)
    if override is not None:
        return override
    return file_registry.get_prompt(version)  # lanza PromptVersionDesconocida si no existe en ningún lado


def set_prompt(version: str, contenido: str) -> None:
    if not contenido or not contenido.strip():
        raise ValueError("El contenido del prompt no puede estar vacío.")
    db.upsert_prompt(version, contenido)


def delete_prompt_override(version: str) -> bool:
    """Borra el override en DB (si existe). La versión sigue disponible si
    también existe como archivo — esto solo revierte al contenido de archivo."""
    return db.delete_prompt_override(version)


def list_prompts() -> list[dict]:
    versiones_archivo = set(file_registry.available_versions())
    versiones_override = db.list_prompt_override_versions()
    todas = sorted(versiones_archivo | versiones_override)

    resultado = []
    for version in todas:
        resultado.append(
            {
                "version": version,
                "origen": "personalizado" if version in versiones_override else "archivo",
                "contenido": get_prompt(version),
            }
        )
    return resultado


__all__ = ["get_prompt", "set_prompt", "delete_prompt_override", "list_prompts", "PromptVersionDesconocida"]
