"""Tests for domain invariants — version immutability, archived workflows, step ordering."""

import pytest

from app.domain.exceptions import (
    ArchivedWorkflowError,
    StepOrderError,
    VersionModificationError,
    WorkflowExecutionError,
)
from app.services import workflow_service, execution_service


class TestVersionImmutability:
    """Published versions cannot be modified."""

    def test_cannot_add_step_to_published_version(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(db, version.id, 1, "AI")
            workflow_service.publish_version(db, version.id)

            with pytest.raises(VersionModificationError):
                workflow_service.add_step(db, version.id, 2, "VALIDATION")

    def test_cannot_delete_step_from_published_version(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            step = workflow_service.add_step(db, version.id, 1, "AI")
            workflow_service.publish_version(db, version.id)

            with pytest.raises(VersionModificationError):
                workflow_service.delete_step(db, step.id)


class TestArchivedWorkflow:
    """Archived workflows block execution and version creation."""

    def test_cannot_create_version_on_archived_workflow(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            workflow_service.archive_workflow(db, workflow.id)

            with pytest.raises(ArchivedWorkflowError):
                workflow_service.create_version(db, workflow.id, 1)

    def test_cannot_execute_archived_workflow(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(db, version.id, 1, "AI")
            workflow_service.publish_version(db, version.id)
            workflow_service.archive_workflow(db, workflow.id)

            with pytest.raises(ArchivedWorkflowError):
                execution_service.create_run(db, version.id, {})


class TestUnpublishedExecution:
    """Cannot execute unpublished versions."""

    def test_cannot_execute_unpublished_version(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(db, version.id, 1, "AI")

            with pytest.raises(WorkflowExecutionError):
                execution_service.create_run(db, version.id, {})


class TestStepOrdering:
    """Step order invariants: start at 1, sequential, no gaps, no duplicates."""

    def test_step_order_must_start_at_1(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)

            with pytest.raises(StepOrderError, match="Expected 1"):
                workflow_service.add_step(db, version.id, 2, "AI")

    def test_step_order_must_be_sequential(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(db, version.id, 1, "AI")

            with pytest.raises(StepOrderError, match="Expected 2"):
                workflow_service.add_step(db, version.id, 3, "VALIDATION")

    def test_step_order_no_duplicates(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(db, version.id, 1, "AI")

            with pytest.raises(StepOrderError):
                workflow_service.add_step(db, version.id, 1, "VALIDATION")

    def test_step_order_cannot_be_zero(self, app, db):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)

            with pytest.raises(StepOrderError, match="must be >= 1"):
                workflow_service.add_step(db, version.id, 0, "AI")
