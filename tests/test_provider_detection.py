from app.services.provider_detection import detectar_proveedor


def test_detecta_anthropic():
    assert detectar_proveedor("sk-ant-api03-abc123") == "anthropic"


def test_detecta_openai_formatos():
    assert detectar_proveedor("sk-proj-abc123") == "openai"
    assert detectar_proveedor("sk-svcacct-abc123") == "openai"
    assert detectar_proveedor("sk-org-abc123") == "openai"
    assert detectar_proveedor("sk-legacy-abc123") == "openai"


def test_detecta_google():
    assert detectar_proveedor("AIzaSyABCDEF1234567890") == "google"


def test_formato_desconocido_da_none():
    assert detectar_proveedor("esto-no-es-una-key-reconocible") is None


def test_ignora_espacios_alrededor():
    assert detectar_proveedor("  sk-ant-api03-abc123  ") == "anthropic"
