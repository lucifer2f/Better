"""Tests for the state machine — transition rules and terminal states."""

import pytest

from app.domain.enums import RunState
from app.domain.exceptions import InvalidStateTransition
from app.domain import state_machine


class TestValidTransitions:
    """Verify all allowed transitions work correctly."""

    def test_pending_to_running(self):
        result = state_machine.start(RunState.PENDING)
        assert result == RunState.RUNNING

    def test_running_to_completed(self):
        result = state_machine.complete(RunState.RUNNING)
        assert result == RunState.COMPLETED

    def test_running_to_failed(self):
        result = state_machine.fail(RunState.RUNNING)
        assert result == RunState.FAILED


class TestInvalidTransitions:
    """Verify all forbidden transitions raise InvalidStateTransition."""

    def test_cannot_start_from_running(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.start(RunState.RUNNING)

    def test_cannot_start_from_completed(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.start(RunState.COMPLETED)

    def test_cannot_start_from_failed(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.start(RunState.FAILED)

    def test_cannot_complete_from_pending(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.complete(RunState.PENDING)

    def test_cannot_fail_from_pending(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.fail(RunState.PENDING)


class TestTerminalStates:
    """COMPLETED and FAILED are terminal — no transitions out."""

    def test_completed_is_terminal_no_start(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.start(RunState.COMPLETED)

    def test_completed_is_terminal_no_complete(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.complete(RunState.COMPLETED)

    def test_completed_is_terminal_no_fail(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.fail(RunState.COMPLETED)

    def test_failed_is_terminal_no_start(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.start(RunState.FAILED)

    def test_failed_is_terminal_no_complete(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.complete(RunState.FAILED)

    def test_failed_is_terminal_no_fail(self):
        with pytest.raises(InvalidStateTransition):
            state_machine.fail(RunState.FAILED)
