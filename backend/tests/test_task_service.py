"""
tests/test_task_service.py

Service-layer tests for task_service.

Focus areas:
  - Task creation and project-existence guard.
  - All valid status transitions.
  - All invalid status transitions (including terminal DONE state).
  - Graceful handling of invalid status strings.
  - Idempotent same-status update (user edit added in Phase 4).
"""

import pytest

from app.errors import (
    InvalidTransitionError,
    ProjectNotFoundError,
    TaskNotFoundError,
    ValidationFailedError,
)
from app.models.enums import TaskPriority, TaskStatus
from app.services.project_service import create_project
from app.services.task_service import create_task, get_task, update_task_status


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_project(db, name: str = "Test Project"):
    """Create and return a project. Keeps test bodies focused on task logic."""
    return create_project({"name": name})


def _make_task(db, project_id: int, title: str = "Test Task"):
    """Create and return a task with minimal required fields."""
    return create_task({"project_id": project_id, "title": title})


# ---------------------------------------------------------------------------
# create_task
# ---------------------------------------------------------------------------

def test_create_task_success(db):
    """
    A task created with valid data is persisted with correct defaults.
    Status defaults to TODO, priority defaults to MEDIUM.
    """
    project = _make_project(db)

    task = create_task({
        "project_id": project.id,
        "title": "Write unit tests",
        "description": "Cover the service layer",
        "priority": TaskPriority.HIGH.value,
    })

    assert task.id is not None
    assert task.project_id == project.id
    assert task.title == "Write unit tests"
    assert task.description == "Cover the service layer"
    assert task.status == TaskStatus.TODO
    assert task.priority == TaskPriority.HIGH
    assert task.created_at is not None
    assert task.updated_at is not None


def test_create_task_default_priority_is_medium(db):
    """A task created without an explicit priority defaults to MEDIUM."""
    project = _make_project(db)

    task = create_task({"project_id": project.id, "title": "Default priority task"})

    assert task.priority == TaskPriority.MEDIUM


def test_create_task_invalid_project(db):
    """
    Creating a task that references a non-existent project raises
    ProjectNotFoundError before any DB write occurs.
    """
    with pytest.raises(ProjectNotFoundError):
        create_task({"project_id": 99999, "title": "Orphan Task"})


# ---------------------------------------------------------------------------
# get_task
# ---------------------------------------------------------------------------

def test_get_task_not_found(db):
    """get_task raises TaskNotFoundError for a missing task id."""
    with pytest.raises(TaskNotFoundError):
        get_task(99999)


# ---------------------------------------------------------------------------
# update_task_status — valid transitions
# ---------------------------------------------------------------------------

def test_valid_transition_todo_to_in_progress(db):
    """TODO → IN_PROGRESS is an allowed forward transition."""
    project = _make_project(db)
    task = _make_task(db, project.id)
    assert task.status == TaskStatus.TODO

    updated = update_task_status(task.id, "IN_PROGRESS")

    assert updated.status == TaskStatus.IN_PROGRESS


def test_valid_transition_in_progress_to_done(db):
    """IN_PROGRESS → DONE is an allowed forward transition."""
    project = _make_project(db)
    task = _make_task(db, project.id)

    update_task_status(task.id, "IN_PROGRESS")
    updated = update_task_status(task.id, "DONE")

    assert updated.status == TaskStatus.DONE


def test_valid_transition_todo_to_done(db):
    """TODO → DONE is explicitly allowed (skip IN_PROGRESS)."""
    project = _make_project(db)
    task = _make_task(db, project.id)

    updated = update_task_status(task.id, "DONE")

    assert updated.status == TaskStatus.DONE


# ---------------------------------------------------------------------------
# update_task_status — invalid transitions
# ---------------------------------------------------------------------------

def test_invalid_transition_done_to_todo(db):
    """
    DONE is a terminal state. Any transition out of DONE must raise
    InvalidTransitionError — the state machine has no exit from DONE.
    """
    project = _make_project(db)
    task = _make_task(db, project.id)
    update_task_status(task.id, "DONE")

    with pytest.raises(InvalidTransitionError):
        update_task_status(task.id, "TODO")


def test_invalid_transition_done_to_in_progress(db):
    """DONE → IN_PROGRESS is also forbidden (symmetry check)."""
    project = _make_project(db)
    task = _make_task(db, project.id)
    update_task_status(task.id, "DONE")

    with pytest.raises(InvalidTransitionError):
        update_task_status(task.id, "IN_PROGRESS")


def test_invalid_transition_in_progress_to_todo(db):
    """IN_PROGRESS → TODO is a backward transition and is not allowed."""
    project = _make_project(db)
    task = _make_task(db, project.id)
    update_task_status(task.id, "IN_PROGRESS")

    with pytest.raises(InvalidTransitionError):
        update_task_status(task.id, "TODO")


# ---------------------------------------------------------------------------
# update_task_status — bad input
# ---------------------------------------------------------------------------

def test_invalid_status_string_raises_validation_error(db):
    """
    A status string that is not a valid TaskStatus member raises
    ValidationFailedError before any transition logic is evaluated.
    """
    project = _make_project(db)
    task = _make_task(db, project.id)

    with pytest.raises(ValidationFailedError):
        update_task_status(task.id, "FLYING")


# ---------------------------------------------------------------------------
# update_task_status — idempotency
# ---------------------------------------------------------------------------

def test_idempotent_status_update_allowed(db):
    """
    Setting a task's status to its current value is a no-op.
    The service returns the unchanged task without raising an error.
    This reflects the user's edit: same-status is silently accepted.
    """
    project = _make_project(db)
    task = _make_task(db, project.id)
    update_task_status(task.id, "IN_PROGRESS")

    # Updating to the same status should not raise.
    result = update_task_status(task.id, "IN_PROGRESS")

    assert result.status == TaskStatus.IN_PROGRESS
