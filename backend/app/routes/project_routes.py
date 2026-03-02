"""
routes/project_routes.py

HTTP bindings for the Project resource.

Responsibilities (and ONLY these):
  - Parse and validate the request body via schema.load().
  - Call the appropriate service function.
  - Serialise the result via schema.dump().
  - Return the correct HTTP status code.

Prohibited:
  - Business logic of any kind.
  - Direct database queries.
  - Domain exception handling (delegated to centralised handlers in errors.py).
"""

from flask import Blueprint, jsonify, request

from app.schemas import ProjectCreateSchema, ProjectResponseSchema
from app.services import create_project, delete_project, get_all_projects, get_project

projects_bp = Blueprint("projects", __name__)

_create_schema = ProjectCreateSchema()
_response_schema = ProjectResponseSchema()


@projects_bp.get("")
def list_projects_route():
    """GET /api/projects — Return all projects."""
    projects = get_all_projects()
    return jsonify(_response_schema.dump(projects, many=True)), 200


@projects_bp.post("")
def create_project_route():
    """POST /api/projects — Create a new project."""
    data = _create_schema.load(request.get_json(silent=True) or {})
    project = create_project(data)
    return jsonify(_response_schema.dump(project)), 201


@projects_bp.get("/<int:project_id>")
def get_project_route(project_id: int):
    """GET /api/projects/<id> — Retrieve a project by id."""
    project = get_project(project_id)
    return jsonify(_response_schema.dump(project)), 200


@projects_bp.delete("/<int:project_id>")
def delete_project_route(project_id: int):
    """DELETE /api/projects/<id> — Delete a project if it has no tasks."""
    delete_project(project_id)
    return "", 204
