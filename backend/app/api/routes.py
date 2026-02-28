"""Flask API routes responsible for handling HTTP requests.

This module acts as a thin controller layer that parses incoming requests,
delegates operations to the appropriate service, and formats the responses.
All business logic is handled within the service layer.
"""

from __future__ import annotations

import json
from typing import Any

from flask import Blueprint, jsonify, request
from pydantic import ValidationError

from app.ai.ai_client import MockAIClient
from app.models.models import Base
from app.schemas.schemas import (
    RunCreate,
    RunResponse,
    StepCreate,
    StepResponse,
    StepRunResponse,
    VersionCreate,
    VersionResponse,
    WorkflowCreate,
    WorkflowResponse,
)
from app.services import execution_service, workflow_service

api = Blueprint("api", __name__, url_prefix="/api")

# Initialize the default AI client, which can be swapped out during testing.
_ai_client = MockAIClient()


def _get_db():
    """Retrieve the active database session from the current Flask application context."""
    from flask import current_app
    return current_app.extensions["db_session"]


def _step_to_dict(step) -> dict[str, Any]:
    """Convert a Step model instance into a dictionary, parsing any JSON-formatted fields."""
    return {
        "id": step.id,
        "workflow_version_id": step.workflow_version_id,
        "step_order": step.step_order,
        "step_type": step.step_type,
        "config": json.loads(step.config),
        "input_schema": json.loads(step.input_schema),
        "output_schema": json.loads(step.output_schema),
        "max_retries": step.max_retries,
    }


def _run_to_dict(run) -> dict[str, Any]:
    """Convert a WorkflowRun model instance into a dictionary, parsing any JSON-formatted fields."""
    return {
        "id": run.id,
        "workflow_version_id": run.workflow_version_id,
        "state": run.state,
        "input_payload": json.loads(run.input_payload),
        "output_payload": json.loads(run.output_payload),
        "created_at": run.created_at.isoformat() if run.created_at else None,
    }


def _step_run_to_dict(sr) -> dict[str, Any]:
    """Convert a StepRun model instance into a dictionary, parsing any JSON-formatted fields."""
    return {
        "id": sr.id,
        "workflow_run_id": sr.workflow_run_id,
        "step_id": sr.step_id,
        "state": sr.state,
        "input_payload": json.loads(sr.input_payload),
        "output_payload": json.loads(sr.output_payload),
        "error_message": sr.error_message,
        "started_at": sr.started_at.isoformat() if sr.started_at else None,
        "completed_at": sr.completed_at.isoformat() if sr.completed_at else None,
    }


# Workflow Endpoints

@api.route("/workflows", methods=["POST"])
def create_workflow_route():
    data = WorkflowCreate(**request.get_json())
    db = _get_db()
    workflow = workflow_service.create_workflow(db, data.name, data.description)
    return jsonify(WorkflowResponse.model_validate(workflow).model_dump(mode="json")), 201


@api.route("/workflows", methods=["GET"])
def list_workflows_route():
    db = _get_db()
    workflows = workflow_service.list_workflows(db)
    return jsonify([
        WorkflowResponse.model_validate(w).model_dump(mode="json")
        for w in workflows
    ])


@api.route("/workflows/<int:workflow_id>", methods=["GET"])
def get_workflow_route(workflow_id: int):
    db = _get_db()
    workflow = workflow_service.get_workflow(db, workflow_id)
    return jsonify(WorkflowResponse.model_validate(workflow).model_dump(mode="json"))


@api.route("/workflows/<int:workflow_id>/archive", methods=["POST"])
def archive_workflow_route(workflow_id: int):
    db = _get_db()
    workflow = workflow_service.archive_workflow(db, workflow_id)
    return jsonify(WorkflowResponse.model_validate(workflow).model_dump(mode="json"))


# Version Endpoints

@api.route("/workflows/<int:workflow_id>/versions", methods=["POST"])
def create_version_route(workflow_id: int):
    data = VersionCreate(**request.get_json())
    db = _get_db()
    version = workflow_service.create_version(db, workflow_id, data.version_number)
    return jsonify(VersionResponse.model_validate(version).model_dump(mode="json")), 201


@api.route("/workflows/<int:workflow_id>/versions", methods=["GET"])
def list_versions_route(workflow_id: int):
    db = _get_db()
    versions = workflow_service.list_versions(db, workflow_id)
    return jsonify([
        VersionResponse.model_validate(v).model_dump(mode="json")
        for v in versions
    ])


@api.route("/versions/<int:version_id>/publish", methods=["POST"])
def publish_version_route(version_id: int):
    db = _get_db()
    version = workflow_service.publish_version(db, version_id)
    return jsonify(VersionResponse.model_validate(version).model_dump(mode="json"))


# Step Endpoints

@api.route("/versions/<int:version_id>/steps", methods=["POST"])
def add_step_route(version_id: int):
    data = StepCreate(**request.get_json())
    db = _get_db()
    step = workflow_service.add_step(
        db, version_id, data.step_order, data.step_type,
        data.config, data.input_schema, data.output_schema, data.max_retries,
    )
    return jsonify(_step_to_dict(step)), 201


@api.route("/versions/<int:version_id>/steps", methods=["GET"])
def list_steps_route(version_id: int):
    db = _get_db()
    steps = workflow_service.get_steps(db, version_id)
    return jsonify([_step_to_dict(s) for s in steps])


@api.route("/steps/<int:step_id>", methods=["DELETE"])
def delete_step_route(step_id: int):
    db = _get_db()
    workflow_service.delete_step(db, step_id)
    return jsonify({"message": "Step deleted"}), 200


# Run Endpoints

@api.route("/versions/<int:version_id>/runs", methods=["POST"])
def create_run_route(version_id: int):
    data = RunCreate(**request.get_json())
    db = _get_db()
    run = execution_service.create_run(db, version_id, data.input_payload)
    return jsonify(_run_to_dict(run)), 201


@api.route("/versions/<int:version_id>/runs", methods=["GET"])
def list_runs_route(version_id: int):
    db = _get_db()
    runs = execution_service.list_runs(db, version_id)
    return jsonify([_run_to_dict(r) for r in runs])


@api.route("/runs/<int:run_id>/execute", methods=["POST"])
def execute_run_route(run_id: int):
    db = _get_db()
    run = execution_service.execute_run(db, run_id, _ai_client)
    return jsonify(_run_to_dict(run))


@api.route("/runs/<int:run_id>", methods=["GET"])
def get_run_route(run_id: int):
    db = _get_db()
    run = execution_service.get_run(db, run_id)
    return jsonify(_run_to_dict(run))


@api.route("/runs/<int:run_id>/steps", methods=["GET"])
def get_step_runs_route(run_id: int):
    db = _get_db()
    step_runs = execution_service.get_step_runs(db, run_id)
    return jsonify([_step_run_to_dict(sr) for sr in step_runs])
