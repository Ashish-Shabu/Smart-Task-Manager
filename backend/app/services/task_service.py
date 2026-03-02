"""
services/task_service.py

All business logic for the Task domain.

Rules for this module:
  - No Flask imports.
  - No schema imports.
  - Returns model instances or raises domain exceptions.
  - State transition logic lives ONLY in update_task_status — nowhere else.
  - All DB access for Task lives here.
"""

from __future__ import annotations

from app.errors import (
    InvalidTransitionError,
    ProjectNotFoundError,
    TaskNotFoundError,
    ValidationFailedError,
)
from app.extensions import db
from app.logging_config import get_logger
from app.models.enums import TaskPriority, TaskStatus
from app.models.task import Task
from app.services.project_service import get_project

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Allowed status transitions.
# Defined as a constant so the rule is readable and easy to extend.
# DONE is absent from the keys — any transition out of DONE is forbidden.
# ---------------------------------------------------------------------------
ALLOWED_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.TODO: {TaskStatus.IN_PROGRESS, TaskStatus.DONE},
    TaskStatus.IN_PROGRESS: {TaskStatus.DONE},
}


def create_task(data: dict) -> Task:
    """
    Create and persist a new Task after verifying project existence.

    Args:
        data: Deserialised, validated dict from TaskCreateSchema.
              Expected keys: project_id, title.
              Optional keys: description, priority, due_date.

    Returns:
        The newly created and committed Task instance.

    Raises:
        ProjectNotFoundError: If the referenced project does not exist.
    """
    # Validate project existence before creating the task.
    # get_project raises ProjectNotFoundError if missing — no extra check needed.
    get_project(data["project_id"])

    # Resolve priority string → enum (schema already validated the value).
    priority_str = data.get("priority", TaskPriority.MEDIUM.value)
    priority = TaskPriority(priority_str)

    task = Task(
        project_id=data["project_id"],
        title=data["title"],
        description=data.get("description"),
        priority=priority,
        due_date=data.get("due_date"),
        # status intentionally omitted — model default (TODO) applies.
    )

    db.session.add(task)
    db.session.commit()
    logger.info(
        "Task created [id=%s title=%r project_id=%s]",
        task.id, task.title, task.project_id,
    )
    return task


def get_task(task_id: int) -> Task:
    """
    Fetch a Task by primary key.

    Raises:
        TaskNotFoundError: If no task with the given id exists.
    """
    task = db.session.get(Task, task_id)
    if task is None:
        raise TaskNotFoundError(f"Task {task_id} not found.")
    return task


def get_tasks_by_project(project_id: int) -> list[Task]:
    """
    Return all tasks belonging to a project, ordered by creation date.

    Raises:
        ProjectNotFoundError: If the project does not exist.
    """
    get_project(project_id)  # raises ProjectNotFoundError if missing
    return db.session.execute(
        db.select(Task)
        .where(Task.project_id == project_id)
        .order_by(Task.created_at)
    ).scalars().all()


def update_task_status(task_id: int, new_status_str: str) -> Task:
    """
    Apply a status transition to an existing Task.

    This is the ONLY place in the system that enforces state transition rules.
    No route, schema, or model may enforce these rules.

    Allowed transitions:
        TODO        → IN_PROGRESS, DONE
        IN_PROGRESS → DONE
        DONE        → (none — all transitions forbidden)

    Args:
        task_id:        Primary key of the task to update.
        new_status_str: String representation of the desired status
                        (e.g. "IN_PROGRESS"). Must be a valid TaskStatus value.

    Returns:
        The updated and committed Task instance.

    Raises:
        TaskNotFoundError:      If the task does not exist.
        ValidationFailedError:  If new_status_str is not a valid TaskStatus value.
        InvalidTransitionError: If the transition from current status is not allowed.
    """
    task = get_task(task_id)

    # Resolve the incoming string to a TaskStatus enum member.
    try:
        new_status = TaskStatus(new_status_str)
    except ValueError:
        valid = [s.value for s in TaskStatus]
        raise ValidationFailedError(
            f"{new_status_str!r} is not a valid status. Must be one of: {valid}."
        )

    current_status = task.status

    if new_status == current_status:
        return task

    # DONE is a terminal state — no exit allowed.
    if current_status == TaskStatus.DONE:
        raise InvalidTransitionError(
            f"Task {task_id} is in DONE state and cannot be transitioned "
            f"to any other status."
        )

    # Check whether the transition is explicitly permitted.
    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        raise InvalidTransitionError(
            f"Transition from {current_status.value!r} to "
            f"{new_status.value!r} is not allowed."
        )

    task.status = new_status
    db.session.commit()

    logger.info(
        "Task status updated [id=%s %s → %s]",
        task_id, current_status.value, new_status.value,
    )
    return task
