from enum import Enum


class RecruitmentApplicationStatusKey(str, Enum):
    APPLIED = "applied"
    SCREEN = "screen"
    INTERVIEW = "interview"
    OFFER = "offer"
    HIRED = "hired"
    REJECTED = "rejected"


_PROGRESSION: list[RecruitmentApplicationStatusKey] = [
    RecruitmentApplicationStatusKey.APPLIED,
    RecruitmentApplicationStatusKey.SCREEN,
    RecruitmentApplicationStatusKey.INTERVIEW,
    RecruitmentApplicationStatusKey.OFFER,
    RecruitmentApplicationStatusKey.HIRED,
]

TERMINAL_STATUS_KEYS = frozenset({RecruitmentApplicationStatusKey.HIRED, RecruitmentApplicationStatusKey.REJECTED})


def _build_transitions() -> dict[RecruitmentApplicationStatusKey, frozenset[RecruitmentApplicationStatusKey]]:
    table: dict[RecruitmentApplicationStatusKey, frozenset[RecruitmentApplicationStatusKey]] = {}
    for i, key in enumerate(_PROGRESSION):
        if key in TERMINAL_STATUS_KEYS:
            table[key] = frozenset()
        else:
            table[key] = frozenset(set(_PROGRESSION[i + 1 :]) | {RecruitmentApplicationStatusKey.REJECTED})
    table[RecruitmentApplicationStatusKey.REJECTED] = frozenset()
    return table


ALLOWED_TRANSITIONS = _build_transitions()


def can_transition(current: RecruitmentApplicationStatusKey, target: RecruitmentApplicationStatusKey) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, frozenset())
