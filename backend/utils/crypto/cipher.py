from cryptography.fernet import Fernet, InvalidToken, MultiFernet

VERSION_PREFIX = "v1:"


class CryptoKeyMissing(RuntimeError):
    def __init__(self) -> None:
        super().__init__(
            "No encryption key configured. Set APP_CONFIG__CRYPTO__KEY in .env "
            "(generate one with: python -m backend.scripts.generate_crypto_key). "
            "Personal-data columns cannot be read or written without it."
        )


_fernet: MultiFernet | None = None


def _cipher() -> MultiFernet:
    global _fernet
    if _fernet is None:
        from backend.config.config import settings

        primary = (settings.crypto.key or "").strip()
        if not primary:
            raise CryptoKeyMissing()
        keys = [primary] + [k.strip() for k in (settings.crypto.old_keys or "").split(",") if k.strip()]
        _fernet = MultiFernet([Fernet(k.encode()) for k in keys])
    return _fernet


def reset_cipher_cache() -> None:
    global _fernet
    _fernet = None


def encrypt(value: str | None) -> str | None:
    if value is None or value == "":
        return value
    return VERSION_PREFIX + _cipher().encrypt(value.encode()).decode()


def decrypt(value: str | None) -> str | None:
    if value is None or value == "":
        return value
    if not value.startswith(VERSION_PREFIX):
        return value
    token = value[len(VERSION_PREFIX) :]
    try:
        return _cipher().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise ValueError(
            "Could not decrypt a personal-data value: wrong key, or the row was "
            "modified outside the application. Check APP_CONFIG__CRYPTO__KEY "
            "(and APP_CONFIG__CRYPTO__OLD_KEYS after a rotation)."
        ) from exc


def is_encrypted(value: str | None) -> bool:
    return bool(value) and value.startswith(VERSION_PREFIX)
