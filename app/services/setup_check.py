"""Chequeo de entorno compartido entre scripts/check_setup.py (CLI) y GET /health.

Reporta, con detalle accionable, qué falta para poder levantar el servicio —
para que instalar el proyecto sea trazable en vez de fallar en silencio.
"""
import importlib
import os
import sys
from dataclasses import dataclass

from app.config import DATA_DIR, REQUIRED_ENV_VARS
from app.prompts.registry import PromptVersionDesconocida, available_versions, get_prompt
from app.security.crypto import is_master_key_valid
from app.services import credentials_service

_PYTHON_MINIMO = (3, 11)

_MODULOS_REQUERIDOS = (
    "fastapi",
    "uvicorn",
    "pydantic",
    "cryptography",
    "langchain",
    "langchain_anthropic",
    "langchain_openai",
    "langchain_google_genai",
    "httpx",
    "tenacity",
    "PIL",
)


@dataclass
class CheckResult:
    nombre: str
    ok: bool
    detalle: str


def _check_python() -> CheckResult:
    actual = sys.version_info[:2]
    ok = actual >= _PYTHON_MINIMO
    detalle = f"Python {'.'.join(map(str, actual))} (mínimo {'.'.join(map(str, _PYTHON_MINIMO))})"
    return CheckResult("python", ok, detalle)


def _check_dependencias() -> CheckResult:
    faltantes = []
    for modulo in _MODULOS_REQUERIDOS:
        try:
            importlib.import_module(modulo)
        except ImportError as exc:
            faltantes.append(f"{modulo} ({exc})")
    if faltantes:
        return CheckResult(
            "dependencias",
            False,
            "Faltan/fallan: " + "; ".join(faltantes) + ". Corre: pip install -r requirements.txt",
        )
    return CheckResult("dependencias", True, f"{len(_MODULOS_REQUERIDOS)} paquetes requeridos importables")


def _check_env_vars() -> CheckResult:
    faltantes = [v for v in REQUIRED_ENV_VARS if not os.environ.get(v)]
    if faltantes:
        return CheckResult(
            "variables_de_entorno",
            False,
            f"Faltan: {', '.join(faltantes)}. Revisa .env.example para saber cómo generarlas.",
        )
    if not is_master_key_valid():
        return CheckResult(
            "variables_de_entorno",
            False,
            "APP_MASTER_KEY presente pero no es una key Fernet válida (usa Fernet.generate_key()).",
        )
    return CheckResult("variables_de_entorno", True, f"{', '.join(REQUIRED_ENV_VARS)} presentes y válidas")


def _check_prompts() -> CheckResult:
    try:
        versiones = available_versions()
        if not versiones:
            return CheckResult("prompts", False, "No hay ninguna versión de prompt registrada.")
        for version in versiones:
            get_prompt(version)  # lanza si el archivo no existe o está vacío
        return CheckResult("prompts", True, f"Versiones disponibles: {versiones}")
    except PromptVersionDesconocida as exc:
        return CheckResult("prompts", False, str(exc))


def _check_db_escribible() -> CheckResult:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        prueba = DATA_DIR / ".write_test"
        prueba.write_text("ok", encoding="utf-8")
        prueba.unlink()
        return CheckResult("base_de_datos", True, f"Directorio escribible: {DATA_DIR}")
    except OSError as exc:
        return CheckResult("base_de_datos", False, f"No se puede escribir en {DATA_DIR}: {exc}")


def run_checks() -> list[CheckResult]:
    return [
        _check_python(),
        _check_dependencias(),
        _check_env_vars(),
        _check_prompts(),
        _check_db_escribible(),
    ]


def providers_configurados_informativo() -> dict[str, bool]:
    """Informativo, NO bloquea el arranque: cero, uno o los tres proveedores pueden
    no tener credencial todavía sin que eso sea un error de instalación."""
    try:
        return credentials_service.configured_status()
    except Exception:
        return {}
