from enum import Enum


class RecruitmentTaskStatusKey(str, Enum):
    CREATED = "created"
    IN_PROCESS = "in_process"
    FULFILLED = "fulfilled"
    REJECTED = "rejected"


CLOSED_STATUS_KEYS = frozenset({RecruitmentTaskStatusKey.FULFILLED, RecruitmentTaskStatusKey.REJECTED})

ALLOWED_TRANSITIONS: dict[RecruitmentTaskStatusKey, frozenset[RecruitmentTaskStatusKey]] = {
    RecruitmentTaskStatusKey.CREATED: frozenset(
        {RecruitmentTaskStatusKey.IN_PROCESS, RecruitmentTaskStatusKey.REJECTED}
    ),
    RecruitmentTaskStatusKey.IN_PROCESS: frozenset(
        {
            RecruitmentTaskStatusKey.CREATED,
            RecruitmentTaskStatusKey.FULFILLED,
            RecruitmentTaskStatusKey.REJECTED,
        }
    ),
    RecruitmentTaskStatusKey.FULFILLED: frozenset({RecruitmentTaskStatusKey.IN_PROCESS}),
    RecruitmentTaskStatusKey.REJECTED: frozenset(
        {RecruitmentTaskStatusKey.CREATED, RecruitmentTaskStatusKey.IN_PROCESS}
    ),
}


def can_transition(current: RecruitmentTaskStatusKey, target: RecruitmentTaskStatusKey) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, frozenset())
