from dataclasses import dataclass, field

from backend.api_v1.person_events.person_event_status.person_event_status_model import (
    STATUS_APPLIED,
    STATUS_DRAFT,
    STATUS_READY,
)
from backend.utils.state_machine import InvalidTransitionError, StateMachine


@dataclass
class PersonEventTransitionCtx:
    event_id: int | None = None
    audit: list[str] = field(default_factory=list)


person_event_sm: StateMachine[str, str, PersonEventTransitionCtx] = StateMachine()


@person_event_sm.transition(STATUS_DRAFT, STATUS_READY, STATUS_READY)
def _to_ready(ctx: PersonEventTransitionCtx) -> None:
    ctx.audit.append("draft -> ready")


@person_event_sm.transition(STATUS_READY, STATUS_DRAFT, STATUS_DRAFT)
def _back_to_draft(ctx: PersonEventTransitionCtx) -> None:
    ctx.audit.append("ready -> draft")


@person_event_sm.transition(STATUS_READY, STATUS_APPLIED, STATUS_APPLIED)
def _to_applied(ctx: PersonEventTransitionCtx) -> None:
    ctx.audit.append("ready -> applied")


@person_event_sm.transition(STATUS_APPLIED, STATUS_READY, STATUS_READY)
def _revert_to_ready(ctx: PersonEventTransitionCtx) -> None:
    ctx.audit.append("applied -> ready (revert)")


class InvalidPersonEventTransition(Exception):
    def __init__(self, current: str, target: str) -> None:
        super().__init__(f"Illegal person event transition: {current!r} -> {target!r}")
        self.current = current
        self.target = target


def resolve_person_event_transition(
    current_status_name: str,
    target_status_name: str,
    event_id: int | None = None,
) -> str:
    ctx = PersonEventTransitionCtx(event_id=event_id)
    try:
        return person_event_sm.handle(ctx, current_status_name, target_status_name)
    except InvalidTransitionError as exc:
        raise InvalidPersonEventTransition(current_status_name, target_status_name) from exc


def allowed_targets(current_status_name: str) -> list[str]:
    return [dst for (src, _ev, dst) in person_event_sm.transitions() if src == current_status_name]
