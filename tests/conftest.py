"""Configuración compartida de pytest.

Fija variables de entorno de prueba ANTES de que se importe app.config (conftest.py
se carga antes de recolectar los módulos de test), y aísla la base de datos en un
directorio temporal para no tocar data/extractions.db real.
"""
import os
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

_TEST_DB_DIR = tempfile.mkdtemp(prefix="extraccion-recibos-ia-tests-")
os.environ.setdefault("APP_MASTER_KEY", Fernet.generate_key().decode())
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token")
os.environ["DB_PATH_OVERRIDE"] = str(Path(_TEST_DB_DIR) / "test.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402

ADMIN_TOKEN = os.environ["ADMIN_TOKEN"]


@pytest.fixture(autouse=True)
def _clean_db():
    db.init_db()
    with db.db_session() as conn:
        conn.execute("DELETE FROM extractions")
        conn.execute("DELETE FROM provider_credentials")
        conn.execute("DELETE FROM prompts")
        conn.execute("DELETE FROM client_keys")
    yield


@pytest.fixture()
def client():
    return TestClient(fastapi_app)


@pytest.fixture()
def client_api_key():
    """Crea un cliente de prueba y devuelve su API key en claro (solo se puede
    obtener una vez, igual que en el endpoint real)."""
    from app.services import client_service

    return client_service.create_client("cliente-de-prueba")


@pytest.fixture()
def client_headers(client_api_key):
    return {"X-Client-Key": client_api_key}


def set_provider_credential_from_env(provider_name: str, env_var: str) -> bool:
    """Si env_var tiene una API key real, la guarda cifrada para ese proveedor.

    Devuelve False (sin tocar nada) si la variable no está presente, para que
    el llamador decida hacer pytest.skip en vez de fingir que se probó algo.
    """
    api_key = os.environ.get(env_var)
    if not api_key:
        return False
    from app.services import credentials_service

    credentials_service.set_credential(api_key, provider=provider_name)
    return True
