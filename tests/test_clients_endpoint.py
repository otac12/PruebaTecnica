from tests.conftest import ADMIN_TOKEN


def test_post_clients_sin_token_da_401(client):
    resp = client.post("/clients", json={"cliente": "acme"})
    assert resp.status_code == 401


def test_post_clients_crea_y_devuelve_key_una_vez(client):
    resp = client.post(
        "/clients", json={"cliente": "acme"}, headers={"X-Admin-Token": ADMIN_TOKEN}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["cliente"] == "acme"
    assert body["api_key"].startswith("ck_")


def test_get_clients_sin_token_da_401(client):
    resp = client.get("/clients")
    assert resp.status_code == 401


def test_get_clients_lista_sin_exponer_keys(client):
    client.post("/clients", json={"cliente": "acme"}, headers={"X-Admin-Token": ADMIN_TOKEN})

    resp = client.get("/clients", headers={"X-Admin-Token": ADMIN_TOKEN})
    assert resp.status_code == 200
    body = resp.json()
    assert any(c["cliente"] == "acme" and c["activo"] is True for c in body)
    assert "ck_" not in resp.text


def test_key_generada_funciona_para_llamar_extract(client):
    creado = client.post(
        "/clients", json={"cliente": "acme"}, headers={"X-Admin-Token": ADMIN_TOKEN}
    ).json()

    resp = client.get("/extractions", headers={"X-Client-Key": creado["api_key"]})
    assert resp.status_code == 200
    assert resp.json() == []


def test_revocar_cliente_invalida_su_key(client):
    creado = client.post(
        "/clients", json={"cliente": "acme"}, headers={"X-Admin-Token": ADMIN_TOKEN}
    ).json()

    resp = client.delete("/clients/acme", headers={"X-Admin-Token": ADMIN_TOKEN})
    assert resp.status_code == 200
    assert resp.json()["revocado"] is True

    resp = client.get("/extractions", headers={"X-Client-Key": creado["api_key"]})
    assert resp.status_code == 401


def test_revocar_cliente_inexistente_no_falla(client):
    resp = client.delete("/clients/no-existe", headers={"X-Admin-Token": ADMIN_TOKEN})
    assert resp.status_code == 200
    assert resp.json()["revocado"] is False
