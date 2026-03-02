"""
errors.py

Defines the domain exception hierarchy and centralized Flask error handlers.

Domain exceptions are registered here so the service layer can raise them
without knowing anything about HTTP. Error handlers convert them to structured
JSON responses with correct HTTP status codes.

No business logic lives here — this file is purely about error mapping.
"""

from __future__ import annotations

from flask import Flask, jsonify
from werkzeug.exceptions import NotFound, MethodNotAllowed


# ---------------------------------------------------------------------------
# Domain exception hierarchy
# ---------------------------------------------------------------------------

class DomainError(Exception):
    """Base class for all domain-level exceptions."""


class ProjectNotFoundError(DomainError):
    """Raised when a referenced project does not exist."""


class TaskNotFoundError(DomainError):
    """Raised when a referenced task does not exist."""


class InvalidTransitionError(DomainError):
    """Raised when a disallowed status transition is attempted."""


class ValidationFailedError(DomainError):
    """Raised when service-layer validation rejects the input."""


class ProjectHasTasksError(DomainError):
    """Raised when a delete is attempted on a project that still owns tasks."""


# ---------------------------------------------------------------------------
# Error handler registration
# ---------------------------------------------------------------------------

def register_error_handlers(app: Flask) -> None:
    """
    Attach all error handlers to the Flask application instance.
    Called once by the app factory — never called at module import time.
    """

    @app.errorhandler(ProjectNotFoundError)
    @app.errorhandler(TaskNotFoundError)
    def handle_not_found(error: DomainError):
        return jsonify({"error": str(error), "code": 404}), 404

    @app.errorhandler(InvalidTransitionError)
    def handle_conflict(error: DomainError):
        return jsonify({"error": str(error), "code": 409}), 409

    @app.errorhandler(ValidationFailedError)
    def handle_validation(error: DomainError):
        return jsonify({"error": str(error), "code": 400}), 400

    @app.errorhandler(ProjectHasTasksError)
    def handle_project_has_tasks(error: DomainError):
        return jsonify({"error": str(error), "code": 409}), 409

    @app.errorhandler(NotFound)
    def handle_404(error):
        return jsonify({"error": "Resource not found", "code": 404}), 404

    @app.errorhandler(MethodNotAllowed)
    def handle_405(error):
        return jsonify({"error": "Method not allowed", "code": 405}), 405

    @app.errorhandler(Exception)
    def handle_unexpected(error: Exception):
        # Logged in services; here we return a safe generic message.
        return jsonify({"error": "An unexpected error occurred.", "code": 500}), 500
