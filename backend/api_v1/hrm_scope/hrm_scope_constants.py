HRM_GROUP_NAME = "HRM"

BYPASS_GROUP_NAMES = frozenset({"admin", "HRS", "dev"})


def _norm(name: str) -> str:
    return (name or "").strip().lower()


def has_bypass(group_names: list[str]) -> bool:
    wanted = {_norm(n) for n in BYPASS_GROUP_NAMES}
    return any(_norm(g) in wanted for g in group_names)


def is_hrm(group_names: list[str]) -> bool:
    return any(_norm(g) == _norm(HRM_GROUP_NAME) for g in group_names)


STORE_CATEGORY_KEY = "store"
DIRECTORATE_CATEGORY_KEY = "directorate"
