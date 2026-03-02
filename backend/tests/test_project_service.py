"""
tests/test_project_service.py

Service-layer tests for project_service.

All tests call service functions directly — no routes, no HTTP client,
no mocking. The real SQLite in-memory database is used throughout.
"""

import pytest

from app.errors import ProjectHasTasksError, ProjectNotFoundError
from app.services.project_service import (
    create_project,
    delete_project,
    get_project,
)
from app.services.task_service import create_task


# ---------------------------------------------------------------------------
# create_project
# ---------------------------------------------------------------------------

def test_create_project_success(db):
    """A project created with a valid name is persisted and returned."""
    project = create_project({"name": "Alpha Project"})

    assert project.id is not None
    assert project.name == "Alpha Project"
    assert project.created_at is not None


# ---------------------------------------------------------------------------
# get_project
# ---------------------------------------------------------------------------

def test_get_project_returns_existing(db):
    """get_project returns the correct project when it exists."""
    created = create_project({"name": "Beta Project"})

    fetched = get_project(created.id)

    assert fetched.id == created.id
    assert fetched.name == "Beta Project"


def test_get_project_not_found(db):
    """get_project raises ProjectNotFoundError for a missing id."""
    with pytest.raises(ProjectNotFoundError):
        get_project(99999)


# ---------------------------------------------------------------------------
# delete_project
# ---------------------------------------------------------------------------

def test_delete_project_success(db):
    """A project with no tasks is deleted without error."""
    project = create_project({"name": "Gamma Project"})
    project_id = project.id

    delete_project(project_id)

    with pytest.raises(ProjectNotFoundError):
        get_project(project_id)


def test_delete_project_not_found(db):
    """delete_project raises ProjectNotFoundError for a missing id."""
    with pytest.raises(ProjectNotFoundError):
        delete_project(99999)


def test_delete_project_with_tasks_raises_error(db):
    """
    A project that owns tasks cannot be deleted.
    The domain rule 'no orphan tasks' is enforced by the service,
    not by a DB cascade.
    """
    project = create_project({"name": "Delta Project"})
    create_task({
        "project_id": project.id,
        "title": "Blocking Task",
    })

    with pytest.raises(ProjectHasTasksError):
        delete_project(project.id)

    # Project must still exist after the failed deletion attempt.
    surviving = get_project(project.id)
    assert surviving.id == project.id
