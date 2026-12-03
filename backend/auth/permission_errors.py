from backend.api_v1.base.errors import DomainError


class PermissionDeniedSet(DomainError):
    message_key = "permissionDeniedSet"

    def __init__(self, operation: str, essences: list[str]) -> None:
        essences_str = ", ".join(sorted(essences))
        self.template_vars = {
            "operation": operation,
            "essences": essences_str,
        }
        self.fallback = f"Permission denied: '{operation}' on {{{essences_str}}} is not granted to your groups."
        super().__init__(self.fallback)
