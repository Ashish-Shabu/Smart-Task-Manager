"""
services/project_service.py

All business logic for the Project domain.

Rules for this module:
  - No Flask imports (no request context, no jsonify).
  - No schema imports.
  - Returns model instances or raises domain exceptions — never dicts or JSON.
  - All DB access lives here; routes never query the DB directly.
"""

from __future__ import annotations

from app.errors import ProjectHasTasksError, ProjectNotFoundError
from app.extensions import db
from app.logging_config import get_logger
from app.models.project import Project

logger = get_logger(__name__)


def get_all_projects() -> list[Project]:
    """
    Return all projects ordered by creation date (oldest first).
    No business logic — pure data retrieval.
    """
    return db.session.execute(
        db.select(Project).order_by(Project.created_at)
    ).scalars().all()


def create_project(data: dict) -> Project:
    """
    Persist a new Project and return the created instance.

    Args:
        data: Deserialised, validated dict from ProjectCreateSchema.
              Expected keys: name (str).

    Returns:
        The newly created and committed Project instance.
    """
    project = Project(name=data["name"])
    db.session.add(project)
    db.session.commit()
    logger.info("Project created [id=%s name=%r]", project.id, project.name)
    return project


def get_project(project_id: int) -> Project:
    """
    Fetch a Project by primary key.

    Raises:
        ProjectNotFoundError: If no project with the given id exists.
    """
    project = db.session.get(Project, project_id)
    if project is None:
        raise ProjectNotFoundError(f"Project {project_id} not found.")
    return project


def delete_project(project_id: int) -> None:
    """
    Delete a Project if it exists and has no associated tasks.

    Raises:
        ProjectNotFoundError:  If no project with the given id exists.
        ProjectHasTasksError:  If the project still owns one or more tasks.
                               Deletion is blocked to preserve referential
                               integrity at the domain level.
    """
    project = get_project(project_id)  # raises ProjectNotFoundError if missing

    if project.tasks:
        raise ProjectHasTasksError(
            f"Project {project_id} cannot be deleted because it has "
            f"{len(project.tasks)} task(s) assigned to it."
        )

    db.session.delete(project)
    db.session.commit()
    logger.info("Project deleted [id=%s]", project_id)
