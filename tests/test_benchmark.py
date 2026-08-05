from app.services import benchmark_service
from tests.conftest import ADMIN_TOKEN, set_provider_credential_from_env


def test_post_benchmark_sin_admin_token_da_401(client):
    resp = client.post("/benchmark", json={})
    assert resp.status_code == 401


def test_post_benchmark_con_admin_token_funciona(client):
    resp = client.post("/benchmark", json={}, headers={"X-Admin-Token": ADMIN_TOKEN})
    assert resp.status_code == 200
    assert resp.json()["providers_evaluados"] == []


def test_sin_ningun_proveedor_configurado_todos_quedan_omitidos():
    reporte = benchmark_service.ejecutar_benchmark()
    assert reporte["providers_evaluados"] == []
    omitidos = {item["provider"] for item in reporte["providers_omitidos"]}
    assert omitidos == {"anthropic", "openai", "google"}
    for item in reporte["providers_omitidos"]:
        assert item["motivo"] == "credencial no configurada"


def test_prompt_version_desconocida_lanza_error():
    import pytest

    from app.prompts.registry import PromptVersionDesconocida

    with pytest.raises(PromptVersionDesconocida):
        benchmark_service.ejecutar_benchmark(prompt_version="version-que-no-existe")


def test_benchmark_real_con_anthropic_configurado():
    import pytest

    if not set_provider_credential_from_env("anthropic", "ANTHROPIC_API_KEY"):
        pytest.skip("anthropic: credencial no configurada (ANTHROPIC_API_KEY ausente en el entorno)")

    reporte = benchmark_service.ejecutar_benchmark(providers=["anthropic"])

    assert len(reporte["providers_evaluados"]) == 1
    resumen = reporte["providers_evaluados"][0]
    assert resumen["provider"] == "anthropic"
    assert resumen["documentos_procesados"] == 2
    assert 0.0 <= resumen["tasa_ok"] <= 1.0

    omitidos = {item["provider"] for item in reporte["providers_omitidos"]}
    assert omitidos == {"openai", "google"}
