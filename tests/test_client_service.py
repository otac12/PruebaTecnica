import pytest

from app.services import client_service


def test_create_client_devuelve_key_con_prefijo():
    api_key = client_service.create_client("acme")
    assert api_key.startswith("ck_")


def test_resolve_client_con_key_valida():
    api_key = client_service.create_client("acme")
    assert client_service.resolve_client(api_key) == "acme"


def test_resolve_client_con_key_invalida_da_none():
    assert client_service.resolve_client("ck_no-existe") is None


def test_resolve_client_con_key_vacia_da_none():
    assert client_service.resolve_client("") is None


def test_revoke_client_invalida_la_key():
    api_key = client_service.create_client("acme")
    assert client_service.revoke_client("acme") is True
    assert client_service.resolve_client(api_key) is None


def test_revoke_client_inexistente_da_false():
    assert client_service.revoke_client("no-existe") is False


def test_create_client_nombre_vacio_lanza_error():
    with pytest.raises(ValueError):
        client_service.create_client("   ")


def test_list_clients_incluye_estado_activo():
    client_service.create_client("acme")
    listado = client_service.list_clients()
    acme = next(c for c in listado if c["cliente"] == "acme")
    assert acme["activo"] == 1
