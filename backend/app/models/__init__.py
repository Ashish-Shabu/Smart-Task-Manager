# models/__init__.py
#
# Public API for the models package.
# All other modules import from here — never from sub-modules directly.
# This keeps internal restructuring invisible to the rest of the application.
#
# Import order matters: enums first (no dependencies),
# then project and task (which depend on enums).

from app.models.enums import TaskPriority, TaskStatus  # noqa: F401
from app.models.project import Project                  # noqa: F401
from app.models.task import Task                        # noqa: F401
