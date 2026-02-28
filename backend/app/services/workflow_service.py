"""Workflow service — CRUD operations with domain invariant enforcement.

This is the application layer. It coordinates between the domain rules
and the database. No business logic lives in the routes; it all goes here.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy.orm import Session

from app.domain.enums import StepType
from app.domain.invariants import (
    assert_valid_step_order,
    assert_version_is_published,
    assert_version_not_published,
    assert_workflow_not_archived,
)
from app.models.models import Step, Workflow, WorkflowVersion

logger = logging.getLogger(__name__)


# ── Workflow CRUD ───────────────────────────────────────────

def create_workflow(db: Session, name: str, description: str | None = None) -> Workflow:
    workflow = Workflow(name=name, description=description)
    db.add(workflow)
    db.commit()
    db.refresh(workflow)
    logger.info("workflow=%d | event=created | name=%s", workflow.id, name)
    return workflow


def get_workflow(db: Session, workflow_id: int) -> Workflow:
    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not workflow:
        raise ValueError(f"Workflow {workflow_id} not found")
    return workflow


def list_workflows(db: Session) -> list[Workflow]:
    return db.query(Workflow).order_by(Workflow.created_at.desc()).all()


def archive_workflow(db: Session, workflow_id: int) -> Workflow:
    workflow = get_workflow(db, workflow_id)
    workflow.archived = True
    db.commit()
    db.refresh(workflow)
    logger.info("workflow=%d | event=archived", workflow_id)
    return workflow


# ── Version CRUD ────────────────────────────────────────────

def create_version(
    db: Session, workflow_id: int, version_number: int
) -> WorkflowVersion:
    workflow = get_workflow(db, workflow_id)
    assert_workflow_not_archived(workflow.archived, workflow_id)

    version = WorkflowVersion(
        workflow_id=workflow_id, version_number=version_number
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    logger.info(
        "workflow=%d | version=%d | event=version_created",
        workflow_id, version.id,
    )
    return version


def get_version(db: Session, version_id: int) -> WorkflowVersion:
    version = db.query(WorkflowVersion).filter(
        WorkflowVersion.id == version_id
    ).first()
    if not version:
        raise ValueError(f"Version {version_id} not found")
    return version


def list_versions(db: Session, workflow_id: int) -> list[WorkflowVersion]:
    return (
        db.query(WorkflowVersion)
        .filter(WorkflowVersion.workflow_id == workflow_id)
        .order_by(WorkflowVersion.version_number)
        .all()
    )


def publish_version(db: Session, version_id: int) -> WorkflowVersion:
    version = get_version(db, version_id)
    version.is_published = True
    db.commit()
    db.refresh(version)
    logger.info("version=%d | event=published", version_id)
    return version


# ── Step CRUD ───────────────────────────────────────────────

def add_step(
    db: Session,
    version_id: int,
    step_order: int,
    step_type: str,
    config: dict[str, Any] | None = None,
    input_schema: dict[str, Any] | None = None,
    output_schema: dict[str, Any] | None = None,
    max_retries: int = 0,
) -> Step:
    version = get_version(db, version_id)

    # Guard: cannot modify published version
    assert_version_not_published(version.is_published, version_id)

    # Guard: step order must be sequential
    existing_orders = [s.step_order for s in version.steps]
    assert_valid_step_order(existing_orders, step_order)

    # Validate step type
    StepType(step_type)

    step = Step(
        workflow_version_id=version_id,
        step_order=step_order,
        step_type=step_type,
        config=json.dumps(config or {}),
        input_schema=json.dumps(input_schema or {}),
        output_schema=json.dumps(output_schema or {}),
        max_retries=max_retries,
    )
    db.add(step)
    db.commit()
    db.refresh(step)
    logger.info(
        "version=%d | step=%d | event=step_added | type=%s | order=%d",
        version_id, step.id, step_type, step_order,
    )
    return step


def get_steps(db: Session, version_id: int) -> list[Step]:
    return (
        db.query(Step)
        .filter(Step.workflow_version_id == version_id)
        .order_by(Step.step_order)
        .all()
    )


def delete_step(db: Session, step_id: int) -> None:
    step = db.query(Step).filter(Step.id == step_id).first()
    if not step:
        raise ValueError(f"Step {step_id} not found")
    version = get_version(db, step.workflow_version_id)
    assert_version_not_published(version.is_published, version.id)
    db.delete(step)
    db.commit()
    logger.info("step=%d | event=step_deleted", step_id)
