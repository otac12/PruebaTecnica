from app import db
from tests.conftest import ADMIN_TOKEN


def test_post_credentials_sin_token_da_401(client):
    resp = client.post("/credentials", json={"api_key": "sk-ant-real-123"})
    assert resp.status_code == 401


def test_post_credentials_con_token_invalido_da_401(client):
    resp = client.post(
        "/credentials",
        json={"api_key": "sk-ant-real-123"},
        headers={"X-Admin-Token": "token-incorrecto"},
    )
    assert resp.status_code == 401


def test_post_credentials_auto_detecta_anthropic(client):
    resp = client.post(
        "/credentials",
        json={"api_key": "sk-ant-api03-real-123"},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["provider"] == "anthropic"
    assert body["auto_detectado"] is True


def test_post_credentials_auto_detecta_openai_svcacct(client):
    resp = client.post(
        "/credentials",
        json={"api_key": "sk-svcacct-real-123"},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["provider"] == "openai"
    assert body["auto_detectado"] is True


def test_post_credentials_provider_explicito_no_se_marca_auto_detectado(client):
    resp = client.post(
        "/credentials",
        json={"api_key": "sk-ant-real-123", "provider": "anthropic"},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["provider"] == "anthropic"
    assert body["auto_detectado"] is False


def test_post_credentials_formato_no_reconocido_sin_provider_da_400(client):
    resp = client.post(
        "/credentials",
        json={"api_key": "esto-no-se-reconoce"},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    assert resp.status_code == 400


def test_post_credentials_cifra_en_disco(client):
    plaintext = "sk-ant-real-super-secreta-123"
    resp = client.post(
        "/credentials",
        json={"api_key": plaintext},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    assert resp.status_code == 200

    stored_ciphertext = db.get_credential("anthropic")
    assert stored_ciphertext is not None
    assert plaintext not in stored_ciphertext
    assert stored_ciphertext != plaintext


def test_get_credentials_nunca_expone_la_key(client):
    client.post(
        "/credentials",
        json={"api_key": "sk-ant-real-123"},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )

    resp = client.get("/credentials")
    assert resp.status_code == 200
    body = resp.json()

    by_provider = {item["provider"]: item for item in body}
    assert by_provider["anthropic"]["configurado"] is True
    assert by_provider["openai"]["configurado"] is False
    assert by_provider["google"]["configurado"] is False
    assert "sk-ant-real-123" not in resp.text
    assert "api_key" not in body[0]
