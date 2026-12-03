from pydantic import BaseModel


class CryptoConfig(BaseModel):
    key: str = ""

    old_keys: str = ""
