"""Explicit state machine for workflow and step run lifecycle.

Transition table is defined as data, not scattered across methods.
COMPLETED and FAILED are terminal states — no transitions out.
"""

from app.domain.enums import RunState
from app.domain.exceptions import InvalidStateTransition

# Explicit transition table: current_state -> set of allowed next states
_TRANSITIONS: dict[RunState, set[RunState]] = {
    RunState.PENDING: {RunState.RUNNING},
    RunState.RUNNING: {RunState.COMPLETED, RunState.FAILED},
    RunState.COMPLETED: set(),  # terminal
    RunState.FAILED: set(),     # terminal
}


def transition(current: RunState, target: RunState) -> RunState:
    """Validate and return the target state if the transition is allowed.

    Raises InvalidStateTransition if the transition is not in the table.
    """
    allowed = _TRANSITIONS.get(current, set())
    if target not in allowed:
        raise InvalidStateTransition(current.value, target.value)
    return target


def start(current: RunState) -> RunState:
    """Transition from PENDING to RUNNING."""
    return transition(current, RunState.RUNNING)


def complete(current: RunState) -> RunState:
    """Transition from RUNNING to COMPLETED."""
    return transition(current, RunState.COMPLETED)


def fail(current: RunState) -> RunState:
    """Transition from RUNNING to FAILED."""
    return transition(current, RunState.FAILED)
