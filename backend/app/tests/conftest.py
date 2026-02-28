"""Pytest fixtures for the test suite.

Provides:
- Flask test app with in-memory SQLite
- DB session
- Test client
- Mock AI client
"""

from __future__ import annotations

from typing import Any

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app import create_app
from app.ai.ai_client import AIClient, MockAIClient
from app.models.models import Base


@pytest.fixture()
def app():
    """Create a Flask app with in-memory SQLite for testing."""
    test_app = create_app(test_config={
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "TESTING": True,
    })

    # Create tables on the in-memory database
    engine = test_app.extensions["engine"]
    Base.metadata.create_all(bind=engine)

    yield test_app

    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db(app) -> Session:
    """Provide a DB session for direct service-layer testing."""
    session_factory = app.extensions["session_factory"]
    session = session_factory()
    yield session
    session.close()


@pytest.fixture()
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture()
def mock_ai_client() -> MockAIClient:
    """Mock AI client that returns configurable responses."""
    return MockAIClient(fixed_response={"result": "test_output", "score": 0.95})


class FailingAIClient(AIClient):
    """AI client that always raises an exception."""

    def generate(self, prompt: str, context: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("AI service unavailable")


@pytest.fixture()
def failing_ai_client() -> FailingAIClient:
    return FailingAIClient()
