import random
import string
from datetime import datetime

E2E_PREFIX = "E2E_"
_ALPHABET = string.ascii_uppercase + string.digits


def _rand_token(length: int) -> str:
    return "".join(random.choices(_ALPHABET, k=length))


def unique_name(slug: str, max_length: int = 64) -> str:
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    suffix = f"_{stamp}_{_rand_token(4)}"
    room = max_length - len(E2E_PREFIX) - len(suffix)
    if room < 1:
        return f"{E2E_PREFIX}{_rand_token(max_length - len(E2E_PREFIX))}"
    return f"{E2E_PREFIX}{slug[:room]}{suffix}"


def unique_key(max_length: int = 8) -> str:
    prefix = "E2E_" if max_length >= 8 else "E"
    return f"{prefix}{_rand_token(max_length - len(prefix))}"
