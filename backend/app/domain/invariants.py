"""Domain invariants — pure guard functions.

Each function validates a business rule and raises a domain exception
if violated. These are called by the service layer before mutations.
No database access here — just logic over passed-in values.
"""

from __future__ import annotations

from app.domain.exceptions import (
    ArchivedWorkflowError,
    StepOrderError,
    VersionModificationError,
    WorkflowExecutionError,
)


def assert_version_not_published(is_published: bool, version_id: int) -> None:
    """Block any step mutation on a published version."""
    if is_published:
        raise VersionModificationError(version_id)


def assert_version_is_published(is_published: bool, version_id: int) -> None:
    """Only published versions can be executed."""
    if not is_published:
        raise WorkflowExecutionError(
            f"Cannot execute unpublished version {version_id}"
        )


def assert_workflow_not_archived(archived: bool, workflow_id: int) -> None:
    """Block execution and version creation on archived workflows."""
    if archived:
        raise ArchivedWorkflowError(workflow_id)


def assert_valid_step_order(existing_orders: list[int], new_order: int) -> None:
    """Validate step order invariants.

    Rules:
    - Order must be >= 1
    - No duplicate order values
    - New order must be exactly len(existing) + 1 (sequential, no gaps)
    """
    if new_order < 1:
        raise StepOrderError("Step order must be >= 1")

    if new_order in existing_orders:
        raise StepOrderError(f"Duplicate step order: {new_order}")

    expected_next = len(existing_orders) + 1
    if new_order != expected_next:
        raise StepOrderError(
            f"Step order must be sequential. Expected {expected_next}, got {new_order}"
        )
