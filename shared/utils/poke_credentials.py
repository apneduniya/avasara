from cryptography.fernet import Fernet

from infra.config import config


class PokeCredentialConfigError(RuntimeError):
    pass


def _fernet() -> Fernet:
    key = config.POKE_CREDENTIAL_ENCRYPTION_KEY.strip()
    if not key:
        raise PokeCredentialConfigError("POKE_CREDENTIAL_ENCRYPTION_KEY is not configured")
    try:
        return Fernet(key.encode("utf-8"))
    except ValueError as e:
        raise PokeCredentialConfigError("POKE_CREDENTIAL_ENCRYPTION_KEY is invalid") from e


def encrypt_poke_api_key(api_key: str) -> str:
    return _fernet().encrypt(api_key.encode("utf-8")).decode("utf-8")


def decrypt_poke_api_key(encrypted_api_key: str) -> str:
    return _fernet().decrypt(encrypted_api_key.encode("utf-8")).decode("utf-8")


def poke_key_hint(api_key: str) -> str:
    cleaned = api_key.strip()
    if len(cleaned) <= 8:
        return "..." + cleaned[-4:]
    return f"{cleaned[:4]}...{cleaned[-4:]}"
