from collections.abc import Callable, Hashable
from typing import Generic, TypeVar

StateT = TypeVar("StateT", bound=Hashable)
EventT = TypeVar("EventT", bound=Hashable)
CtxT = TypeVar("CtxT")

Action = Callable[[CtxT], None]


class InvalidTransitionError(Exception):
    def __init__(self, state: Hashable, event: Hashable) -> None:
        super().__init__(f"No transition from state={state!r} on event={event!r}")
        self.state = state
        self.event = event


class StateMachine(Generic[StateT, EventT, CtxT]):
    def __init__(self) -> None:
        self._table: dict[tuple[StateT, EventT], tuple[StateT, Action[CtxT] | None]] = {}

    def add_transition(
        self,
        from_state: StateT,
        event: EventT,
        to_state: StateT,
        action: Action[CtxT] | None = None,
    ) -> None:
        key = (from_state, event)
        if key in self._table:
            raise ValueError(f"Transition already registered for state={from_state!r}, event={event!r}")
        self._table[key] = (to_state, action)

    def transition(
        self,
        from_state: StateT | tuple[StateT, ...],
        event: EventT,
        to_state: StateT,
    ) -> Callable[[Action[CtxT]], Action[CtxT]]:
        sources = from_state if isinstance(from_state, tuple) else (from_state,)

        def decorator(fn: Action[CtxT]) -> Action[CtxT]:
            for src in sources:
                self.add_transition(src, event, to_state, fn)
            return fn

        return decorator

    def handle(self, ctx: CtxT, current_state: StateT, event: EventT) -> StateT:
        key = (current_state, event)
        if key not in self._table:
            raise InvalidTransitionError(current_state, event)
        to_state, action = self._table[key]
        if action is not None:
            action(ctx)
        return to_state

    def transitions(self) -> list[tuple[StateT, EventT, StateT]]:
        return [(src, ev, dst) for (src, ev), (dst, _) in self._table.items()]

    def can_handle(self, state: StateT, event: EventT) -> bool:
        return (state, event) in self._table
