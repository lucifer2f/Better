"""Pydantic schemas for request/response validation.

Keeps API boundary clean — Flask routes deserialize into these,
and services return data that serializes through these.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ── Workflow ────────────────────────────────────────────────

class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None


class WorkflowResponse(BaseModel):
    id: int
    name: str
    description: str | None
    archived: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── WorkflowVersion ────────────────────────────────────────

class VersionCreate(BaseModel):
    version_number: int = Field(..., ge=1)


class VersionResponse(BaseModel):
    id: int
    workflow_id: int
    version_number: int
    is_published: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Step ────────────────────────────────────────────────────

class StepCreate(BaseModel):
    step_order: int = Field(..., ge=1)
    step_type: str = Field(..., pattern="^(AI|VALIDATION|TRANSFORM)$")
    config: dict[str, Any] = Field(default_factory=dict)
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    max_retries: int = Field(default=0, ge=0)


class StepResponse(BaseModel):
    id: int
    workflow_version_id: int
    step_order: int
    step_type: str
    config: dict[str, Any]
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    max_retries: int

    model_config = {"from_attributes": True}


# ── WorkflowRun ────────────────────────────────────────────

class RunCreate(BaseModel):
    input_payload: dict[str, Any] = Field(default_factory=dict)


class RunResponse(BaseModel):
    id: int
    workflow_version_id: int
    state: str
    input_payload: dict[str, Any]
    output_payload: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


# ── StepRun ─────────────────────────────────────────────────

class StepRunResponse(BaseModel):
    id: int
    workflow_run_id: int
    step_id: int
    state: str
    input_payload: dict[str, Any]
    output_payload: dict[str, Any]
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None

    model_config = {"from_attributes": True}
