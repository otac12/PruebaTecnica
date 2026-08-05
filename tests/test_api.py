import io

from app import db
from tests.conftest import set_provider_credential_from_env
from tests.fixtures.recibos import recibo_consistente_png


def test_extract_sin_archivo_ni_url_da_400(client):
    resp = client.post("/extract", data={"provider": "anthropic"})
    assert resp.status_code == 400


def test_extract_con_archivo_y_url_da_400(client):
    resp = client.post(
        "/extract",
        data={"provider": "anthropic", "url": "https://ejemplo.com/recibo.png"},
        files={"file": ("recibo.png", io.BytesIO(recibo_consistente_png()), "image/png")},
    )
    assert resp.status_code == 400


def test_extract_provider_invalido_da_400(client):
    resp = client.post(
        "/extract",
        data={"provider": "no-existe"},
        files={"file": ("recibo.png", io.BytesIO(recibo_consistente_png()), "image/png")},
    )
    assert resp.status_code == 400


def test_extract_sin_credencial_configurada_persiste_y_responde_error(client):
    resp = client.post(
        "/extract",
        data={"provider": "openai"},
        files={"file": ("recibo.png", io.BytesIO(recibo_consistente_png()), "image/png")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["estado"] == "error"
    assert "credencial no configurada" in body["razones"][0]


def test_get_extractions_lista_lo_persistido(client):
    db.insert_extraction(
        proveedor_ia="anthropic",
        prompt_version="v1",
        estado="ok",
        razones=[],
        data={
            "proveedor": "CFE",
            "folio": "A1",
            "fecha": "2026-01-15",
            "total": 100.0,
            "conceptos": [{"descripcion": "Consumo", "cantidad": 1, "subtotal": 100.0}],
        },
        tokens_entrada=120,
        tokens_salida=80,
        costo_estimado_usd=0.0015,
        tiempo_segundos=1.2,
    )

    resp = client.get("/extractions")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["estado"] == "ok"
    assert body[0]["data"]["folio"] == "A1"


def test_extract_real_con_anthropic_configurado(client):
    if not set_provider_credential_from_env("anthropic", "ANTHROPIC_API_KEY"):
        import pytest

        pytest.skip("anthropic: credencial no configurada (ANTHROPIC_API_KEY ausente en el entorno)")

    resp = client.post(
        "/extract",
        data={"provider": "anthropic"},
        files={"file": ("recibo.png", io.BytesIO(recibo_consistente_png()), "image/png")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["estado"] in ("ok", "revisar")

    listado = client.get("/extractions").json()
    assert any(item["id"] == body["id"] for item in listado)
