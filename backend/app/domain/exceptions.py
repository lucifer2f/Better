"""Domain exceptions for the workflow orchestrator.

Each exception maps to a specific domain invariant violation.
Flask error handlers convert these into structured JSON responses.
"""


class InvalidStateTransition(Exception):
    """Raised when a state transition violates the state machine rules."""

    def __init__(self, current_state: str, attempted_state: str) -> None:
        self.current_state = current_state
        self.attempted_state = attempted_state
        super().__init__(
            f"Cannot transition from {current_state} to {attempted_state}"
        )


class SchemaValidationError(Exception):
    """Raised when AI output fails JSON schema validation."""

    def __init__(self, errors: str) -> None:
        self.errors = errors
        super().__init__(f"Schema validation failed: {errors}")


class WorkflowExecutionError(Exception):
    """Raised when workflow execution encounters an unrecoverable error."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class VersionModificationError(Exception):
    """Raised when attempting to modify a published workflow version."""

    def __init__(self, version_id: int) -> None:
        self.version_id = version_id
        super().__init__(
            f"Cannot modify published version {version_id}"
        )


class StepOrderError(Exception):
    """Raised when step ordering invariants are violated."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class ArchivedWorkflowError(Exception):
    """Raised when attempting operations on an archived workflow."""

    def __init__(self, workflow_id: int) -> None:
        self.workflow_id = workflow_id
        super().__init__(
            f"Cannot operate on archived workflow {workflow_id}"
        )
