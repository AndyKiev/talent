from backend.api_v1.base.errors import DomainError, NotFoundError


class TestingRunnerDisabled(DomainError):
    message_key = "testingRunnerDisabled"

    def __init__(self) -> None:
        self.template_vars = {}
        self.fallback = "Running tests is turned off in this environment"
        super().__init__(self.fallback)


class TestingRunnerBusy(DomainError):
    message_key = "testingRunnerBusy"

    def __init__(self) -> None:
        self.template_vars = {}
        self.fallback = "Another test run is still in progress"
        super().__init__(self.fallback)


class TestingSuiteUnknown(DomainError):
    message_key = "testingSuiteUnknown"

    def __init__(self, path: str) -> None:
        self.template_vars = {"path": path}
        self.fallback = f"Unknown test suite: {path}"
        super().__init__(self.fallback)


class TestingRunNotFound(NotFoundError):
    message_key = "testingRunNotFound"

    def __init__(self, run_id: str) -> None:
        self.template_vars = {"runId": run_id}
        self.fallback = f"Test run {run_id} not found"
        super().__init__("Test run", "id", run_id)
