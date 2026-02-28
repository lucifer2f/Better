"""Enums for all states and step types.

Using Python's str+Enum pattern so values serialize cleanly to JSON
and can be stored directly in the database as strings.
"""

from enum import Enum


class RunState(str, Enum):
    """State of a WorkflowRun or StepRun."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class StepType(str, Enum):
    """Type of workflow step."""
    AI = "AI"
    VALIDATION = "VALIDATION"
    TRANSFORM = "TRANSFORM"
