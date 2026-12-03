class DomainSuccess(Exception):
    pass


class DeleteSuccess(DomainSuccess):
    message_key = "essenceDeleteSuccess"

    def __init__(self, model: str, name: str) -> None:
        self.template_vars = {"essence": model, "name": name}
        self.fallback = f"{model} '{name}' successfully deleted"
        super().__init__(self.fallback)


class CreateSuccess(DomainSuccess):
    message_key = "essenceCreateSuccess"

    def __init__(self, model: str, name: str) -> None:
        self.template_vars = {"essence": model, "name": name}
        self.fallback = f"{model} '{name}' successfully created"
        super().__init__(self.fallback)


class UpdateSuccess(DomainSuccess):
    message_key = "essenceUpdateSuccess"

    def __init__(self, model: str, name: str) -> None:
        self.template_vars = {"essence": model, "name": name}
        self.fallback = f"{model} '{name}' successfully updated"
        super().__init__(self.fallback)
