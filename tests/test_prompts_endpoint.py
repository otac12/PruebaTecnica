from tests.conftest import ADMIN_TOKEN


def test_get_prompts_lista_versiones_de_archivo_sin_auth(client):
    resp = client.get("/prompts")
    assert resp.status_code == 200
    versiones = {p["version"] for p in resp.json()}
    assert {"v1", "v2", "v3"} <= versiones


def test_post_prompts_sin_token_da_401(client):
    resp = client.post("/prompts", json={"version": "v1", "contenido": "editado"})
    assert resp.status_code == 401


def test_post_prompts_crea_override_y_se_refleja_en_get(client):
    resp = client.post(
        "/prompts",
        json={"version": "v2", "contenido": "prompt editado para la prueba"},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    assert resp.status_code == 204

    listado = client.get("/prompts").json()
    v2 = next(p for p in listado if p["version"] == "v2")
    assert v2["origen"] == "personalizado"
    assert v2["contenido"] == "prompt editado para la prueba"


def test_post_prompts_version_nueva_no_existente_en_archivo(client):
    resp = client.post(
        "/prompts",
        json={"version": "mi-prompt-custom", "contenido": "instrucciones nuevas"},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    assert resp.status_code == 204

    listado = client.get("/prompts").json()
    custom = next(p for p in listado if p["version"] == "mi-prompt-custom")
    assert custom["origen"] == "personalizado"


def test_post_prompts_contenido_vacio_da_422(client):
    # Pydantic valida esto antes de llegar al servicio (campo requerido no vacío).
    resp = client.post(
        "/prompts",
        json={"version": "v1", "contenido": "   "},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    assert resp.status_code == 422


def test_delete_prompts_sin_token_da_401(client):
    resp = client.delete("/prompts/v1")
    assert resp.status_code == 401


def test_delete_prompts_revierte_override_a_archivo(client):
    contenido_original = next(p for p in client.get("/prompts").json() if p["version"] == "v1")["contenido"]

    client.post(
        "/prompts",
        json={"version": "v1", "contenido": "temporalmente editado"},
        headers={"X-Admin-Token": ADMIN_TOKEN},
    )
    resp = client.delete("/prompts/v1", headers={"X-Admin-Token": ADMIN_TOKEN})
    assert resp.status_code == 200
    assert resp.json()["override_borrado"] is True

    v1 = next(p for p in client.get("/prompts").json() if p["version"] == "v1")
    assert v1["contenido"] == contenido_original
    assert v1["origen"] == "archivo"
