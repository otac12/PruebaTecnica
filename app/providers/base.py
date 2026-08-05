"""Interfaz común que deben implementar los providers de LLM."""
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.models import ExtraccionResult


@dataclass
class ExtractionOutcome:
    resultado: ExtraccionResult
    tokens_entrada: int | None
    tokens_salida: int | None
    tiempo_segundos: float
    modelo_usado: str
    max_tokens_usado: int
    temperature_usada: float


class LLMProvider(ABC):
    name: str

    @abstractmethod
    def extract(self, document_bytes: bytes, mime_type: str, prompt_version: str) -> ExtractionOutcome:
        """Extrae datos estructurados de un documento. Debe lanzar excepción en error/timeout,
        nunca devolver silenciosamente un resultado inventado."""
        raise NotImplementedError
