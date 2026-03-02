"""
app/__init__.py

Application factory for the Smart Task Manager backend.

create_app() is the single entry point for constructing a Flask application.
It accepts a config name so callers (tests, run.py, CI) can choose the
appropriate environment without touching global state.

Nothing at module level creates a Flask instance. This guarantees:
  - Tests can spin up isolated app instances per test function.
  - No import-time side effects (no DB connections, no config reads).
  - Extensions never share state across app instances.
"""

from __future__ import annotations

import os
from typing import Optional

from flask import Flask
from flask_cors import CORS

from app.config import config_map
from app.extensions import db
from app.logging_config import configure_logging, get_logger


def create_app(config_name: Optional[str] = None) -> Flask:
    """
    Construct and return a configured Flask application instance.

    Args:
        config_name: Key into config_map ("development", "testing",
                     "production", "default"). Falls back to the
                     FLASK_ENV environment variable, then "default".

    Returns:
        A fully configured Flask application, ready to serve requests.
    """
    app = Flask(__name__)

    # ------------------------------------------------------------------
    # 1. Configuration
    # ------------------------------------------------------------------
    resolved = config_name or os.environ.get("FLASK_ENV", "default")
    config_class = config_map.get(resolved, config_map["default"])
    app.config.from_object(config_class)

    # ------------------------------------------------------------------
    # 2. Logging
    # Must be configured before anything might emit a log line.
    # ------------------------------------------------------------------
    configure_logging(app_debug=app.config.get("DEBUG", False))
    logger = get_logger(__name__)
    logger.info("Starting Smart Task Manager [env=%s]", resolved)

    # ------------------------------------------------------------------
    # 3. Extensions
    # Each extension is initialised against this specific app instance.
    # ------------------------------------------------------------------
    db.init_app(app)
    CORS(app)  # Allow cross-origin requests from the React frontend.

    # ------------------------------------------------------------------
    # 4. Error handlers
    # Registered after extensions so handlers can reference db if needed.
    # ------------------------------------------------------------------
    from app.errors import register_error_handlers  # local import avoids circular risk
    register_error_handlers(app)

    # ------------------------------------------------------------------
    # 5. Blueprints
    # Blueprints are registered here and nowhere else.
    # When routes are implemented, each blueprint import will be added
    # below without touching any other part of this function.
    # ------------------------------------------------------------------
    _register_blueprints(app)

    logger.info("Application factory complete.")
    return app


def _register_blueprints(app: Flask) -> None:
    """
    Register all route Blueprints on the application.

    All API routes are prefixed with /api/ to separate them from any
    future static or non-API endpoints without URL conflicts.

    To add a new resource: create a Blueprint in routes/, import it here,
    and call app.register_blueprint() — no other file needs to change.
    """
    from app.routes.project_routes import projects_bp
    from app.routes.task_routes import tasks_bp

    app.register_blueprint(projects_bp, url_prefix="/api/projects")
    app.register_blueprint(tasks_bp, url_prefix="/api/tasks")
