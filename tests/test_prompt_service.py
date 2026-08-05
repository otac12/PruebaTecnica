import pytest

from app.prompts.registry import PromptVersionDesconocida
from app.services import prompt_service


def test_versiones_de_archivo_disponibles():
    versiones = {p["version"] for p in prompt_service.list_prompts()}
    assert {"v1", "v2", "v3"} <= versiones
    v1 = next(p for p in prompt_service.list_prompts() if p["version"] == "v1")
    assert v1["origen"] == "archivo"
    assert len(v1["contenido"]) > 0


def test_override_tiene_prioridad_sobre_archivo():
    contenido_original = prompt_service.get_prompt("v1")
    prompt_service.set_prompt("v1", "prompt de prueba editado")

    assert prompt_service.get_prompt("v1") == "prompt de prueba editado"
    info = next(p for p in prompt_service.list_prompts() if p["version"] == "v1")
    assert info["origen"] == "personalizado"

    prompt_service.delete_prompt_override("v1")
    assert prompt_service.get_prompt("v1") == contenido_original


def test_version_completamente_nueva_solo_en_db():
    prompt_service.set_prompt("experimental-1", "prompt totalmente nuevo, no existe como archivo")
    assert prompt_service.get_prompt("experimental-1") == "prompt totalmente nuevo, no existe como archivo"

    versiones = {p["version"] for p in prompt_service.list_prompts()}
    assert "experimental-1" in versiones


def test_version_desconocida_lanza_error():
    with pytest.raises(PromptVersionDesconocida):
        prompt_service.get_prompt("no-existe-en-ningun-lado")


def test_set_prompt_contenido_vacio_lanza_error():
    with pytest.raises(ValueError):
        prompt_service.set_prompt("v1", "   ")


def test_delete_override_de_version_sin_override_no_falla():
    assert prompt_service.delete_prompt_override("version-que-nunca-tuvo-override") is False
