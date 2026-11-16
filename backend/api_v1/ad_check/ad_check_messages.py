from backend.api_v1.base.errors import DomainError


class AdCheckNotAllowed(DomainError):
    message_key = "adCheckNotAllowed"

    def __init__(self) -> None:
        self.template_vars = {}
        self.fallback = "Only developer (bypass) accounts may check directory accounts"
        DomainError.__init__(self, self.fallback)


class AdCheckBindRejected(DomainError):
    message_key = "adCheckBindRejected"

    def __init__(self) -> None:
        self.template_vars = {}
        self.fallback = (
            "The directory rejected your own login and password - check your password"
        )
        DomainError.__init__(self, self.fallback)


class AdCheckDirectoryUnreachable(DomainError):
    message_key = "adCheckDirectoryUnreachable"

    def __init__(self) -> None:
        self.template_vars = {}
        self.fallback = "The directory server could not be reached"
        DomainError.__init__(self, self.fallback)
