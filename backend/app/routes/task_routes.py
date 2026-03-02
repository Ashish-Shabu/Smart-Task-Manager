"""
routes/task_routes.py

HTTP bindings for the Task resource.

Responsibilities (and ONLY these):
  - Parse and validate the request body via schema.load().
  - Call the appropriate service function.
  - Serialise the result via schema.dump().
  - Return the correct HTTP status code.

Prohibited:
  - Business logic of any kind.
  - Direct database queries.
  - Transition logic (lives exclusively in task_service.update_task_status).
  - Domain exception handling (delegated to centralised handlers in errors.py).
"""

from flask import Blueprint, jsonify, request

from app.schemas import TaskCreateSchema, TaskResponseSchema, TaskUpdateStatusSchema
from app.services import create_task, get_task, get_tasks_by_project, update_task_status

tasks_bp = Blueprint("tasks", __name__)

_create_schema = TaskCreateSchema()
_update_status_schema = TaskUpdateStatusSchema()
_response_schema = TaskResponseSchema()


@tasks_bp.post("")
def create_task_route():
    """POST /api/tasks — Create a new task under an existing project."""
    data = _create_schema.load(request.get_json(silent=True) or {})
    task = create_task(data)
    return jsonify(_response_schema.dump(task)), 201


@tasks_bp.get("/project/<int:project_id>")
def list_tasks_by_project_route(project_id: int):
    """GET /api/tasks/project/<id> — Return all tasks for a project."""
    tasks = get_tasks_by_project(project_id)
    return jsonify(_response_schema.dump(tasks, many=True)), 200


@tasks_bp.get("/<int:task_id>")
def get_task_route(task_id: int):
    """GET /api/tasks/<id> — Retrieve a task by id."""
    task = get_task(task_id)
    return jsonify(_response_schema.dump(task)), 200


@tasks_bp.patch("/<int:task_id>/status")
def update_task_status_route(task_id: int):
    """PATCH /api/tasks/<id>/status — Transition a task to a new status."""
    data = _update_status_schema.load(request.get_json(silent=True) or {})
    task = update_task_status(task_id, data["status"])
    return jsonify(_response_schema.dump(task)), 200
