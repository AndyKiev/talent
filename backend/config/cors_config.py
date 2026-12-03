from pydantic_settings import BaseSettings


class CORSConfig(BaseSettings):
    origins: list[str]
    credentials: bool
    methods: list = ["*"]
    headers: list = ["*"]
