"""Esquemas Pydantic compartidos por la API, los providers y los servicios."""
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class EstadoExtraccion(str, Enum):
    OK = "ok"
    REVISAR = "revisar"
    ERROR = "error"


class Concepto(BaseModel):
    descripcion: str
    cantidad: float = 1.0
    subtotal: float


class ExtraccionResult(BaseModel):
    """Estructura que el LLM debe devolver (forzada vía structured output)."""

    proveedor: Optional[str] = None
    folio: Optional[str] = None
    fecha: Optional[str] = None  # se valida/parsea después; el LLM puede errar el formato
    total: Optional[float] = None
    conceptos: list[Concepto] = Field(default_factory=list)


class ExtraccionRequest(BaseModel):
    url: Optional[str] = None
    provider: Optional[str] = None
    prompt_version: Optional[str] = None
    model: Optional[str] = None
    max_tokens: Optional[int] = Field(default=None, gt=0, le=8192)
    temperature: Optional[float] = Field(default=None, ge=0, le=2)

    @field_validator("provider")
    @classmethod
    def provider_valido(cls, v):
        from app.config import SUPPORTED_PROVIDERS

        if v is not None and v not in SUPPORTED_PROVIDERS:
            raise ValueError(f"provider debe ser uno de {SUPPORTED_PROVIDERS}")
        return v


class ExtraccionResponse(BaseModel):
    id: int
    cliente: Optional[str] = None
    proveedor_ia: str
    estado: EstadoExtraccion
    razones: list[str] = Field(default_factory=list)
    data: ExtraccionResult
    modelo_usado: Optional[str] = None
    max_tokens_usado: Optional[int] = None
    temperature_usada: Optional[float] = None
    tokens_entrada: Optional[int] = None
    tokens_salida: Optional[int] = None
    costo_estimado_usd: Optional[float] = None
    tiempo_segundos: Optional[float] = None
    creado_en: str

    @classmethod
    def from_row(cls, row: dict) -> "ExtraccionResponse":
        return cls(
            id=row["id"],
            cliente=row.get("cliente"),
            proveedor_ia=row["proveedor_ia"],
            estado=row["estado"],
            razones=row["razones"],
            data=ExtraccionResult(**row["data"]),
            modelo_usado=row.get("modelo_usado"),
            max_tokens_usado=row.get("max_tokens_usado"),
            temperature_usada=row.get("temperature_usada"),
            tokens_entrada=row["tokens_entrada"],
            tokens_salida=row["tokens_salida"],
            costo_estimado_usd=row["costo_estimado_usd"],
            tiempo_segundos=row["tiempo_segundos"],
            creado_en=row["creado_en"],
        )


class CredencialRequest(BaseModel):
    api_key: str
    provider: Optional[str] = None  # si se omite, se auto-detecta por el formato de la key

    @field_validator("provider")
    @classmethod
    def provider_valido(cls, v):
        from app.config import SUPPORTED_PROVIDERS

        if v is not None and v not in SUPPORTED_PROVIDERS:
            raise ValueError(f"provider debe ser uno de {SUPPORTED_PROVIDERS}")
        return v

    @field_validator("api_key")
    @classmethod
    def api_key_no_vacia(cls, v):
        if not v or not v.strip():
            raise ValueError("api_key no puede estar vacía")
        return v


class CredencialConfigurada(BaseModel):
    provider: str
    auto_detectado: bool


class CredencialEstado(BaseModel):
    provider: str
    configurado: bool


class BenchmarkRequest(BaseModel):
    providers: Optional[list[str]] = None
    prompt_version: Optional[str] = None
    max_tokens: Optional[int] = Field(default=None, gt=0, le=8192)
    temperature: Optional[float] = Field(default=None, ge=0, le=2)
    modelos: Optional[dict[str, str]] = None  # override de modelo por proveedor, ej. {"openai": "gpt-4o-mini"}


class PromptRequest(BaseModel):
    version: str
    contenido: str

    @field_validator("version")
    @classmethod
    def version_no_vacia(cls, v):
        if not v or not v.strip():
            raise ValueError("version no puede estar vacía")
        return v.strip()

    @field_validator("contenido")
    @classmethod
    def contenido_no_vacio(cls, v):
        if not v or not v.strip():
            raise ValueError("contenido no puede estar vacío")
        return v


class PromptInfo(BaseModel):
    version: str
    origen: str  # "archivo" | "personalizado"
    contenido: str


class ClienteRequest(BaseModel):
    cliente: str

    @field_validator("cliente")
    @classmethod
    def cliente_no_vacio(cls, v):
        if not v or not v.strip():
            raise ValueError("cliente no puede estar vacío")
        return v.strip()


class ClienteCreado(BaseModel):
    cliente: str
    api_key: str


class ClienteInfo(BaseModel):
    cliente: str
    creado_en: str
    activo: bool
