"""Registro de versiones de prompt, para poder compararlas en /benchmark sin tocar código Python."""
from functools import lru_cache
from pathlib import Path

_PROMPTS_DIR = Path(__file__).resolve().parent

PROMPT_REGISTRY: dict[str, Path] = {
    "v1": _PROMPTS_DIR / "extraccion_v1.txt",
    "v2": _PROMPTS_DIR / "extraccion_v2.txt",
    # v3: variante minimalista, pensada para gastar menos tokens de entrada/salida
    # que v1/v2 — comparar su tasa de 'ok' contra las otras con /benchmark.
    "v3": _PROMPTS_DIR / "extraccion_v3.txt",
    # v4: iterada contra un recibo CFE real de 2 páginas con dos tablas de montos
    # (una regulatoria/informativa y otra el desglose real a pagar). Da instrucciones
    # explícitas de qué tabla usar, qué renglones NO son conceptos sumables (subtotales),
    # que el IVA sí es un concepto aunque se muestre con un %, sinónimos de "folio", y
    # que no se incluya la etiqueta junto con el valor. Ver README para el caso de prueba.
    "v4": _PROMPTS_DIR / "extraccion_v4.txt",
}


class PromptVersionDesconocida(ValueError):
    pass


@lru_cache(maxsize=None)
def get_prompt(version: str) -> str:
    path = PROMPT_REGISTRY.get(version)
    if path is None:
        raise PromptVersionDesconocida(
            f"Versión de prompt '{version}' no existe. Disponibles: {list(PROMPT_REGISTRY)}"
        )
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise PromptVersionDesconocida(f"El archivo de prompt para '{version}' está vacío.")
    return text


def available_versions() -> list[str]:
    return list(PROMPT_REGISTRY)
