"""
models/task.py

Persistence model for Task.
Strictly maps the Task entity to a database table.
No business logic, no validation, no service calls.

Uses SQLAlchemy 2.0 Mapped[] annotations for full compatibility
with the Annotated Declarative Table form.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Enum as SAEnum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.enums import TaskPriority, TaskStatus

if TYPE_CHECKING:
    from app.models.project import Project


class Task(db.Model):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign key — referential integrity enforced at DB level.
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(db.String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # SAEnum stores string values; the DB column rejects values outside the enum.
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(
            TaskStatus,
            values_callable=lambda e: [m.value for m in e],
            name="task_status",
            native_enum=False,
        ),
        nullable=False,
        default=TaskStatus.TODO,
    )

    priority: Mapped[TaskPriority] = mapped_column(
        SAEnum(
            TaskPriority,
            values_callable=lambda e: [m.value for m in e],
            name="task_priority",
            native_enum=False,
        ),
        nullable=False,
        default=TaskPriority.MEDIUM,
    )

    due_date: Mapped[Optional[datetime]] = mapped_column(db.DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    # Automatically updates timestamp when SQLAlchemy modifies the row.
    updated_at: Mapped[datetime] = mapped_column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Many-to-one back-reference to Project.
    project: Mapped["Project"] = relationship(
        "Project",
        back_populates="tasks",
    )

    def __repr__(self) -> str:
        return (
            f"<Task id={self.id} title={self.title!r} "
            f"status={self.status.value} priority={self.priority.value}>"
        )
