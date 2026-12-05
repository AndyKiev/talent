from backend.api_v1.base.errors import DomainError


class TestingNotAllowed(DomainError):
    message_key = "testingNotAllowed"

    def __init__(self) -> None:
        self.template_vars = {}
        self.fallback = "Only developer (bypass) accounts may read the test coverage report"
        DomainError.__init__(self, self.fallback)
