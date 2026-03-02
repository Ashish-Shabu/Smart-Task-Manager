"""
models/project.py

Persistence model for Project.
Strictly maps the Project entity to a database table.
No business logic, no validation, no service calls.

Uses SQLAlchemy 2.0 Mapped[] annotations for full compatibility
with the Annotated Declarative Table form.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db

if TYPE_CHECKING:
    from app.models.task import Task


class Project(db.Model):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(db.String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    # One-to-many: a project owns many tasks.
    # No cascade delete — deletion guard lives in the service layer.
    tasks: Mapped[List["Task"]] = relationship(
        "Task",
        back_populates="project",
    )

    def __repr__(self) -> str:
        return f"<Project id={self.id} name={self.name!r}>"
