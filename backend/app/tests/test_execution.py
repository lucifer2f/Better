"""Tests for execution — step order, failure propagation, schema validation, full run."""

import json
from unittest.mock import MagicMock

import pytest

from app.ai.ai_client import MockAIClient
from app.domain.enums import RunState
from app.services import execution_service, workflow_service
from app.tests.conftest import FailingAIClient


class TestStepExecutionOrder:
    """Steps must execute strictly in order."""

    def test_steps_execute_in_order(self, app, db, mock_ai_client):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(
                db, version.id, 1, "AI",
                config={"prompt": "step 1"},
                output_schema={"type": "object"},
            )
            workflow_service.add_step(
                db, version.id, 2, "AI",
                config={"prompt": "step 2"},
                output_schema={"type": "object"},
            )
            workflow_service.publish_version(db, version.id)

            run = execution_service.create_run(db, version.id, {"data": "input"})
            run = execution_service.execute_run(db, run.id, mock_ai_client)

            step_runs = execution_service.get_step_runs(db, run.id)
            assert len(step_runs) == 2
            # Both completed in order
            assert step_runs[0].state == RunState.COMPLETED.value
            assert step_runs[1].state == RunState.COMPLETED.value
            # First step started before second
            assert step_runs[0].started_at <= step_runs[1].started_at


class TestWorkflowFailsWhenStepFails:
    """If any step fails, the entire workflow run must fail."""

    def test_workflow_fails_on_step_failure(self, app, db, failing_ai_client):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(
                db, version.id, 1, "AI",
                config={"prompt": "will fail"},
            )
            workflow_service.publish_version(db, version.id)

            run = execution_service.create_run(db, version.id, {})
            run = execution_service.execute_run(db, run.id, failing_ai_client)

            assert run.state == RunState.FAILED.value

    def test_second_step_not_executed_after_first_fails(self, app, db, failing_ai_client):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(db, version.id, 1, "AI")
            workflow_service.add_step(db, version.id, 2, "AI")
            workflow_service.publish_version(db, version.id)

            run = execution_service.create_run(db, version.id, {})
            run = execution_service.execute_run(db, run.id, failing_ai_client)

            step_runs = execution_service.get_step_runs(db, run.id)
            # Only one step run created (failed before reaching step 2)
            assert len(step_runs) == 1
            assert step_runs[0].state == RunState.FAILED.value


class TestAISchemaValidation:
    """AI output must be validated against output_schema."""

    def test_schema_validation_failure_fails_step(self, app, db):
        with app.app_context():
            # AI returns {"result": "test_output", "score": 0.95}
            # Schema requires "name" field which the mock doesn't return
            bad_schema = {
                "type": "object",
                "required": ["name"],
                "properties": {"name": {"type": "string"}},
            }
            ai_client = MockAIClient(
                fixed_response={"result": "no_name_field"}
            )

            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(
                db, version.id, 1, "AI",
                config={"prompt": "generate"},
                output_schema=bad_schema,
            )
            workflow_service.publish_version(db, version.id)

            run = execution_service.create_run(db, version.id, {})
            run = execution_service.execute_run(db, run.id, ai_client)

            assert run.state == RunState.FAILED.value
            step_runs = execution_service.get_step_runs(db, run.id)
            assert step_runs[0].state == RunState.FAILED.value
            assert "name" in step_runs[0].error_message

    def test_schema_validation_retries_up_to_max(self, app, db):
        with app.app_context():
            call_count = 0
            good_response = {"name": "valid"}

            class RetryAIClient(MockAIClient):
                def generate(self, prompt, context):
                    nonlocal call_count
                    call_count += 1
                    if call_count < 3:
                        return {"bad": "data"}
                    return good_response

            schema = {
                "type": "object",
                "required": ["name"],
                "properties": {"name": {"type": "string"}},
            }

            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(
                db, version.id, 1, "AI",
                config={"prompt": "retry test"},
                output_schema=schema,
                max_retries=3,
            )
            workflow_service.publish_version(db, version.id)

            run = execution_service.create_run(db, version.id, {})
            run = execution_service.execute_run(db, run.id, RetryAIClient())

            assert run.state == RunState.COMPLETED.value
            assert call_count == 3


class TestCannotRerunCompletedWorkflow:
    """Completed or failed runs cannot be re-executed."""

    def test_cannot_rerun_completed_workflow(self, app, db, mock_ai_client):
        with app.app_context():
            workflow = workflow_service.create_workflow(db, "test")
            version = workflow_service.create_version(db, workflow.id, 1)
            workflow_service.add_step(db, version.id, 1, "AI")
            workflow_service.publish_version(db, version.id)

            run = execution_service.create_run(db, version.id, {})
            run = execution_service.execute_run(db, run.id, mock_ai_client)
            assert run.state == RunState.COMPLETED.value

            # Trying to execute again should fail (state is COMPLETED, not PENDING)
            from app.domain.exceptions import InvalidStateTransition
            with pytest.raises(InvalidStateTransition):
                execution_service.execute_run(db, run.id, mock_ai_client)


class TestSuccessfulFullExecution:
    """Complete end-to-end workflow execution with all step types."""

    def test_full_workflow_with_all_step_types(self, app, db):
        with app.app_context():
            ai_client = MockAIClient(
                fixed_response={"result": "ai_generated", "value": 42}
            )

            workflow = workflow_service.create_workflow(db, "Full Test")
            version = workflow_service.create_version(db, workflow.id, 1)

            # Step 1: AI step
            workflow_service.add_step(
                db, version.id, 1, "AI",
                config={"prompt": "Generate data"},
                output_schema={
                    "type": "object",
                    "required": ["result"],
                    "properties": {"result": {"type": "string"}},
                },
            )

            # Step 2: Validation step
            workflow_service.add_step(
                db, version.id, 2, "VALIDATION",
                output_schema={
                    "type": "object",
                    "required": ["result"],
                    "properties": {"result": {"type": "string"}},
                },
            )

            # Step 3: Transform step
            workflow_service.add_step(
                db, version.id, 3, "TRANSFORM",
                config={"transform_name": "passthrough"},
            )

            workflow_service.publish_version(db, version.id)

            run = execution_service.create_run(
                db, version.id, {"input": "test_data"}
            )
            run = execution_service.execute_run(db, run.id, ai_client)

            # Verify final state
            assert run.state == RunState.COMPLETED.value
            output = json.loads(run.output_payload)
            assert output["result"] == "ai_generated"

            # Verify all step runs completed
            step_runs = execution_service.get_step_runs(db, run.id)
            assert len(step_runs) == 3
            assert all(sr.state == RunState.COMPLETED.value for sr in step_runs)

            # Verify step run timing
            for sr in step_runs:
                assert sr.started_at is not None
                assert sr.completed_at is not None
                assert sr.completed_at >= sr.started_at
