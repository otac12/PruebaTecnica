"""Configuración central: variables de entorno, registro de proveedores y tabla de precios."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
# DB_PATH_OVERRIDE permite a los tests apuntar a una base temporal aislada.
DB_PATH = Path(os.environ["DB_PATH_OVERRIDE"]) if os.environ.get("DB_PATH_OVERRIDE") else DATA_DIR / "extractions.db"

APP_MASTER_KEY = os.environ.get("APP_MASTER_KEY", "")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")

# Timeouts y reintentos para llamadas al proveedor de IA
LLM_TIMEOUT_SECONDS = float(os.environ.get("LLM_TIMEOUT_SECONDS", "30"))
LLM_MAX_RETRIES = int(os.environ.get("LLM_MAX_RETRIES", "2"))

# Parámetros de generación por default; configurables por request en /extract y /benchmark.
DEFAULT_MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", "1024"))
DEFAULT_TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE", "0"))

# Límites de ingesta de documentos (anti-abuso / anti-SSRF)
MAX_DOCUMENT_BYTES = int(os.environ.get("MAX_DOCUMENT_BYTES", str(10 * 1024 * 1024)))  # 10 MB
URL_FETCH_TIMEOUT_SECONDS = float(os.environ.get("URL_FETCH_TIMEOUT_SECONDS", "10"))
ALLOWED_URL_SCHEMES = {"http", "https"}

# Modelo por defecto usado por cada proveedor cuando no se especifica otro
PROVIDER_MODELS = {
    "anthropic": os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929"),
    "openai": os.environ.get("OPENAI_MODEL", "gpt-4o"),
    "google": os.environ.get("GOOGLE_MODEL", "gemini-1.5-pro"),
}

# Precio estimado en USD por 1M de tokens (input, output). Solo para estimar costo en /benchmark;
# valores aproximados, deben ajustarse a la lista de precios vigente del proveedor.
TOKEN_PRICING_USD_PER_MILLION = {
    "anthropic": {"input": 3.0, "output": 15.0},
    "openai": {"input": 2.5, "output": 10.0},
    "google": {"input": 1.25, "output": 5.0},
}

SUPPORTED_PROVIDERS = ("anthropic", "openai", "google")

DEFAULT_PROMPT_VERSION = os.environ.get("DEFAULT_PROMPT_VERSION", "v1")

REQUIRED_ENV_VARS = ("APP_MASTER_KEY", "ADMIN_TOKEN")
