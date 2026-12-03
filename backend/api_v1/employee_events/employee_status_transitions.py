from dataclasses import dataclass, field

from backend.utils.state_machine import InvalidTransitionError, StateMachine

STATUS_WORKING = "working"
STATUS_MATERNITY = "maternity"
STATUS_COSCRIPTION = "coscription"
STATUS_DISMISSED = "dismissed"

ACTIVATION_TARGET = STATUS_WORKING


@dataclass
class StatusTransitionCtx:
    employee_id: int | None = None
    audit: list[str] = field(default_factory=list)


status_sm: StateMachine[str, str, StatusTransitionCtx] = StateMachine()


@status_sm.transition(STATUS_WORKING, STATUS_MATERNITY, STATUS_MATERNITY)
def _to_maternity(ctx: StatusTransitionCtx) -> None:
    ctx.audit.append("working -> maternity")


@status_sm.transition(STATUS_WORKING, STATUS_COSCRIPTION, STATUS_COSCRIPTION)
def _to_coscription(ctx: StatusTransitionCtx) -> None:
    ctx.audit.append("working -> coscription")


@status_sm.transition((STATUS_MATERNITY, STATUS_COSCRIPTION), STATUS_WORKING, STATUS_WORKING)
def _return_to_working(ctx: StatusTransitionCtx) -> None:
    ctx.audit.append("leave -> working")


@status_sm.transition(STATUS_WORKING, STATUS_DISMISSED, STATUS_DISMISSED)
def _to_dismissed(ctx: StatusTransitionCtx) -> None:
    ctx.audit.append("working -> dismissed")


class InvalidStatusTransition(Exception):
    def __init__(self, current: str, target: str) -> None:
        super().__init__(f"Illegal employee status transition: {current!r} -> {target!r}")
        self.current = current
        self.target = target


def resolve_status_transition(
    current_status_name: str,
    target_status_name: str,
    employee_id: int | None = None,
) -> str:
    ctx = StatusTransitionCtx(employee_id=employee_id)
    try:
        return status_sm.handle(ctx, current_status_name, target_status_name)
    except InvalidTransitionError as exc:
        raise InvalidStatusTransition(current_status_name, target_status_name) from exc


def allowed_targets(current_status_name: str) -> list[str]:
    return [
        dst for (src, _ev), dst in (((s, e), d) for (s, e, d) in status_sm.transitions()) if src == current_status_name
    ]
