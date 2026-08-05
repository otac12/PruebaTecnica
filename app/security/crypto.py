"""Cifrado simétrico de credenciales de proveedores de IA usando Fernet.

APP_MASTER_KEY es el único secreto que vive en variable de entorno: se usa
para cifrar/descifrar, nunca se persiste, y sin él las credenciales guardadas
en SQLite son ilegibles.
"""
from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from app.config import APP_MASTER_KEY


class MasterKeyNoConfigurada(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _fernet() -> Fernet:
    if not APP_MASTER_KEY:
        raise MasterKeyNoConfigurada(
            "APP_MASTER_KEY no está configurada. Genera una con "
            "Fernet.generate_key() y ponla en tu .env antes de usar /credentials."
        )
    try:
        return Fernet(APP_MASTER_KEY.encode() if isinstance(APP_MASTER_KEY, str) else APP_MASTER_KEY)
    except (ValueError, TypeError) as exc:
        raise MasterKeyNoConfigurada(
            "APP_MASTER_KEY no es una key Fernet válida. Genera una con Fernet.generate_key()."
        ) from exc


def encrypt(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise MasterKeyNoConfigurada(
            "No se pudo descifrar la credencial: APP_MASTER_KEY no coincide con la usada al guardarla."
        ) from exc


def is_master_key_valid() -> bool:
    try:
        _fernet()
        return True
    except MasterKeyNoConfigurada:
        return False
