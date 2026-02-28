"""Execution service — orchestrates workflow run lifecycle.

Wraps execution in a transaction boundary. Handles AI steps,
validation steps, and transform steps. Manages state transitions
with structured logging at every decision point.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.ai import schema_validator, transform_registry
from app.ai.ai_client import AIClient
from app.domain import state_machine
from app.domain.enums import RunState, StepType
from app.domain.exceptions import (
    SchemaValidationError,
    WorkflowExecutionError,
)
from app.domain.invariants import (
    assert_version_is_published,
    assert_workflow_not_archived,
)
from app.models.models import Step, StepRun, WorkflowRun, WorkflowVersion

logger = logging.getLogger(__name__)


def create_run(
    db: Session, version_id: int, input_payload: dict[str, Any]
) -> WorkflowRun:
    """Create a new workflow run in PENDING state."""
    version = db.query(WorkflowVersion).filter(
        WorkflowVersion.id == version_id
    ).first()
    if not version:
        raise ValueError(f"Version {version_id} not found")

    assert_version_is_published(version.is_published, version_id)
    assert_workflow_not_archived(version.workflow.archived, version.workflow_id)

    run = WorkflowRun(
        workflow_version_id=version_id,
        state=RunState.PENDING.value,
        input_payload=json.dumps(input_payload),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    logger.info("workflow_run=%d | event=created | version=%d", run.id, version_id)
    return run


def execute_run(db: Session, run_id: int, ai_client: AIClient) -> WorkflowRun:
    """Execute all steps of a workflow run in order.

    Transaction boundary: commits on success, rolls back on failure.
    Steps execute strictly in order. If any step fails, the entire run fails.
    """
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise ValueError(f"WorkflowRun {run_id} not found")

    # Transition PENDING → RUNNING
    current_state = RunState(run.state)
    new_state = state_machine.start(current_state)
    run.state = new_state.value
    db.flush()
    logger.info("workflow_run=%d | event=run_started", run.id)

    # Load steps in order
    steps = (
        db.query(Step)
        .filter(Step.workflow_version_id == run.workflow_version_id)
        .order_by(Step.step_order)
        .all()
    )

    if not steps:
        raise WorkflowExecutionError(
            f"Version {run.workflow_version_id} has no steps"
        )

    # Track data flowing through steps
    current_data = json.loads(run.input_payload)

    try:
        for step in steps:
            current_data = _execute_step(db, run, step, current_data, ai_client)

        # All steps completed — transition RUNNING → COMPLETED
        run.state = state_machine.complete(RunState(run.state)).value
        run.output_payload = json.dumps(current_data)
        db.commit()
        logger.info(
            "workflow_run=%d | event=run_completed | final_state=COMPLETED",
            run.id,
        )
    except Exception as exc:
        # Mark run as FAILED and commit so we keep the StepRun failure records
        run.state = RunState.FAILED.value
        db.commit()
        logger.error(
            "workflow_run=%d | event=run_failed | error=%s",
            run.id, str(exc),
        )

    db.refresh(run)
    return run


def _execute_step(
    db: Session,
    run: WorkflowRun,
    step: Step,
    input_data: dict[str, Any],
    ai_client: AIClient,
) -> dict[str, Any]:
    """Execute a single step, creating the StepRun record.

    Returns the output data to be passed to the next step.
    """
    step_run = StepRun(
        workflow_run_id=run.id,
        step_id=step.id,
        state=RunState.PENDING.value,
        input_payload=json.dumps(input_data),
    )
    db.add(step_run)
    db.flush()

    # Transition PENDING → RUNNING
    step_run.state = state_machine.start(RunState(step_run.state)).value
    step_run.started_at = datetime.now(timezone.utc)
    db.flush()
    logger.info(
        "workflow_run=%d | step_run=%d | event=step_started | step_type=%s | order=%d",
        run.id, step_run.id, step.step_type, step.step_order,
    )

    step_type = StepType(step.step_type)
    config = json.loads(step.config)
    output_schema = json.loads(step.output_schema)
    input_schema = json.loads(step.input_schema)

    try:
        # Validate input if schema is defined
        if input_schema:
            schema_validator.validate(input_data, input_schema)

        if step_type == StepType.AI:
            output_data = _execute_ai_step(
                ai_client, config, input_data, output_schema, step.max_retries
            )
        elif step_type == StepType.VALIDATION:
            # Validate input against output schema — pass through unchanged
            schema_validator.validate(input_data, output_schema)
            output_data = input_data
        elif step_type == StepType.TRANSFORM:
            transform_name = config.get("transform_name", "passthrough")
            transform_fn = transform_registry.get(transform_name)
            output_data = transform_fn(input_data)
            # Validate transform output if schema defined
            if output_schema:
                schema_validator.validate(output_data, output_schema)
        else:
            raise WorkflowExecutionError(f"Unknown step type: {step_type}")

        # Step succeeded
        step_run.state = state_machine.complete(RunState(step_run.state)).value
        step_run.output_payload = json.dumps(output_data)
        step_run.completed_at = datetime.now(timezone.utc)
        db.flush()
        logger.info(
            "workflow_run=%d | step_run=%d | event=step_completed",
            run.id, step_run.id,
        )
        return output_data

    except Exception as exc:
        step_run.state = RunState.FAILED.value
        step_run.error_message = str(exc)
        step_run.completed_at = datetime.now(timezone.utc)
        db.flush()
        logger.error(
            "workflow_run=%d | step_run=%d | event=step_failed | error=%s",
            run.id, step_run.id, str(exc),
        )
        raise WorkflowExecutionError(
            f"Step {step.step_order} failed: {exc}"
        ) from exc


def _execute_ai_step(
    ai_client: AIClient,
    config: dict[str, Any],
    input_data: dict[str, Any],
    output_schema: dict[str, Any],
    max_retries: int,
) -> dict[str, Any]:
    """Run AI step with retry logic on schema validation failure."""
    prompt = config.get("prompt", "")
    last_error: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            result = ai_client.generate(prompt, input_data)
            if output_schema:
                schema_validator.validate(result, output_schema)
            return result
        except SchemaValidationError as exc:
            last_error = exc
            logger.warning(
                "event=ai_schema_retry | attempt=%d/%d | error=%s",
                attempt + 1, max_retries + 1, str(exc),
            )

    raise last_error


def get_run(db: Session, run_id: int) -> WorkflowRun:
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise ValueError(f"WorkflowRun {run_id} not found")
    return run


def list_runs(db: Session, version_id: int) -> list[WorkflowRun]:
    return (
        db.query(WorkflowRun)
        .filter(WorkflowRun.workflow_version_id == version_id)
        .order_by(WorkflowRun.created_at.desc())
        .all()
    )


def get_step_runs(db: Session, run_id: int) -> list[StepRun]:
    return (
        db.query(StepRun)
        .filter(StepRun.workflow_run_id == run_id)
        .order_by(StepRun.id)
        .all()
    )
