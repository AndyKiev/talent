from pydantic import BaseModel


class TestingConfig(BaseModel):
    runner_enabled: bool = False
    run_timeout_seconds: int = 4 * 60 * 60
    token_hours: int = 6
