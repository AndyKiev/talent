from typing import Annotated

from pydantic import BaseModel


class LDAPUser(BaseModel):
    user_ukr: str
    full_name: str
    group: list[str]
    exp: Annotated[int, None] = None
    iat: Annotated[int, None] = None


class TokenUser(BaseModel):
    sub: str
    username: str
    user_ukr: str | None = None
    groups: list[str] | None = None
    operations: list[str] | None = None


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"


class RefreshRequest(BaseModel):
    refresh_token: str
