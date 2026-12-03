import hashlib
import hmac

from backend.utils.crypto.cipher import CryptoKeyMissing


def _secret() -> bytes:
    from backend.config.config import settings

    key = (settings.crypto.key or "").strip()
    if not key:
        raise CryptoKeyMissing()
    return hashlib.sha256(b"talent-blind-index-v1|" + key.encode()).digest()


def normalize_for_index(value: str | None) -> str:
    return (value or "").strip().casefold()


def name_blind_index(first_name: str | None, last_name: str | None) -> str:
    payload = f"{normalize_for_index(last_name)}\x1f{normalize_for_index(first_name)}"
    return hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
