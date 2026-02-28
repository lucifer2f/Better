"""SQLAlchemy models with DB-level constraints.

Every state column uses CheckConstraint to restrict values.
Step ordering uses UniqueConstraint to prevent duplicates.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Workflow(Base):
    __tablename__ = "workflows"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    archived = Column(Boolean, default=False, nullable=False)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    versions = relationship(
        "WorkflowVersion", back_populates="workflow", cascade="all, delete-orphan"
    )


class WorkflowVersion(Base):
    __tablename__ = "workflow_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    workflow_id = Column(Integer, ForeignKey("workflows.id"), nullable=False)
    version_number = Column(Integer, nullable=False)
    is_published = Column(Boolean, default=False, nullable=False)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("workflow_id", "version_number", name="uq_workflow_version"),
    )

    workflow = relationship("Workflow", back_populates="versions")
    steps = relationship(
        "Step", back_populates="version", cascade="all, delete-orphan",
        order_by="Step.step_order"
    )
    runs = relationship(
        "WorkflowRun", back_populates="version", cascade="all, delete-orphan"
    )


_VALID_STATES = "state IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED')"
_VALID_STEP_TYPES = "step_type IN ('AI', 'VALIDATION', 'TRANSFORM')"


class Step(Base):
    __tablename__ = "steps"

    id = Column(Integer, primary_key=True, autoincrement=True)
    workflow_version_id = Column(
        Integer, ForeignKey("workflow_versions.id"), nullable=False
    )
    step_order = Column(Integer, nullable=False)
    step_type = Column(String(20), nullable=False)
    config = Column(Text, default="{}", nullable=False)       # JSON string
    input_schema = Column(Text, default="{}", nullable=False)  # JSON string
    output_schema = Column(Text, default="{}", nullable=False) # JSON string
    max_retries = Column(Integer, default=0, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "workflow_version_id", "step_order", name="uq_version_step_order"
        ),
        CheckConstraint(_VALID_STEP_TYPES, name="ck_step_type"),
        CheckConstraint("step_order >= 1", name="ck_step_order_positive"),
        CheckConstraint("max_retries >= 0", name="ck_max_retries_non_negative"),
    )

    version = relationship("WorkflowVersion", back_populates="steps")


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    workflow_version_id = Column(
        Integer, ForeignKey("workflow_versions.id"), nullable=False
    )
    state = Column(String(20), default="PENDING", nullable=False)
    input_payload = Column(Text, default="{}", nullable=False)   # JSON string
    output_payload = Column(Text, default="{}", nullable=False)  # JSON string
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    __table_args__ = (
        CheckConstraint(_VALID_STATES, name="ck_run_state"),
    )

    version = relationship("WorkflowVersion", back_populates="runs")
    step_runs = relationship(
        "StepRun", back_populates="workflow_run", cascade="all, delete-orphan",
        order_by="StepRun.id"
    )


class StepRun(Base):
    __tablename__ = "step_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    workflow_run_id = Column(
        Integer, ForeignKey("workflow_runs.id"), nullable=False
    )
    step_id = Column(Integer, ForeignKey("steps.id"), nullable=False)
    state = Column(String(20), default="PENDING", nullable=False)
    input_payload = Column(Text, default="{}", nullable=False)   # JSON string
    output_payload = Column(Text, default="{}", nullable=False)  # JSON string
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint(_VALID_STATES, name="ck_step_run_state"),
    )

    workflow_run = relationship("WorkflowRun", back_populates="step_runs")
    step = relationship("Step")
