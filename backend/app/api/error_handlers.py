"""Error handlers — convert domain exceptions to JSON responses.

Registered on the Flask app so routes stay clean.
"""

from __future__ import annotations

from flask import Flask, jsonify

from app.domain.exceptions import (
    ArchivedWorkflowError,
    InvalidStateTransition,
    SchemaValidationError,
    StepOrderError,
    VersionModificationError,
    WorkflowExecutionError,
)


def register_error_handlers(app: Flask) -> None:
    """Register all domain exception handlers on the Flask app."""

    @app.errorhandler(InvalidStateTransition)
    def handle_invalid_transition(exc: InvalidStateTransition):
        return jsonify({"error": str(exc), "type": "InvalidStateTransition"}), 409

    @app.errorhandler(SchemaValidationError)
    def handle_schema_error(exc: SchemaValidationError):
        return jsonify({"error": str(exc), "type": "SchemaValidationError"}), 422

    @app.errorhandler(VersionModificationError)
    def handle_version_mod(exc: VersionModificationError):
        return jsonify({"error": str(exc), "type": "VersionModificationError"}), 403

    @app.errorhandler(ArchivedWorkflowError)
    def handle_archived(exc: ArchivedWorkflowError):
        return jsonify({"error": str(exc), "type": "ArchivedWorkflowError"}), 403

    @app.errorhandler(StepOrderError)
    def handle_step_order(exc: StepOrderError):
        return jsonify({"error": str(exc), "type": "StepOrderError"}), 400

    @app.errorhandler(WorkflowExecutionError)
    def handle_execution_error(exc: WorkflowExecutionError):
        return jsonify({"error": str(exc), "type": "WorkflowExecutionError"}), 500

    @app.errorhandler(ValueError)
    def handle_not_found(exc: ValueError):
        return jsonify({"error": str(exc), "type": "NotFound"}), 404

    @app.errorhandler(422)
    def handle_validation_error(exc):
        return jsonify({"error": "Validation error", "type": "ValidationError"}), 422
