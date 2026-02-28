"""Flask application factory.

Creates and configures the Flask app with:
- SQLite database
- Blueprint registration
- Error handler registration
- DB session management
"""

from __future__ import annotations

import logging
import os

from flask import Flask, g
from flask_cors import CORS
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.error_handlers import register_error_handlers
from app.api.routes import api
from app.models.models import Base


def create_app(test_config: dict | None = None) -> Flask:
    """Application factory."""
    app = Flask(__name__)

    # Configuration
    db_path = os.path.join(app.instance_path, "orchestrator.db")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"

    if test_config:
        app.config.update(test_config)

    # Ensure instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)

    # CORS for frontend
    CORS(app)

    # Logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    # Database setup
    engine = create_engine(app.config["SQLALCHEMY_DATABASE_URI"])
    SessionLocal = sessionmaker(bind=engine)

    # Create tables
    Base.metadata.create_all(bind=engine)

    # Store session factory on app
    app.extensions["engine"] = engine
    app.extensions["session_factory"] = SessionLocal

    @app.before_request
    def open_session():
        g.db_session = SessionLocal()
        app.extensions["db_session"] = g.db_session

    @app.teardown_request
    def close_session(exc=None):
        session = g.pop("db_session", None)
        if session is not None:
            session.close()

    # Register blueprints
    app.register_blueprint(api)

    # Register error handlers
    register_error_handlers(app)

    return app
