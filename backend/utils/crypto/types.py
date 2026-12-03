from datetime import date

from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from backend.utils.crypto.cipher import decrypt, encrypt


class EncryptedString(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return encrypt(value)

    def process_result_value(self, value, dialect):
        return decrypt(value)


class EncryptedDate(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        raw = value.isoformat() if isinstance(value, date) else str(value)
        return encrypt(raw)

    def process_result_value(self, value, dialect):
        plain = decrypt(value)
        if plain is None or plain == "":
            return None
        return date.fromisoformat(plain)
