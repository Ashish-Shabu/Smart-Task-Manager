# services/__init__.py
# Public API for the services package.
# Import from here — never from sub-modules directly.

from app.services.project_service import (  # noqa: F401
    create_project,
    delete_project,
    get_all_projects,
    get_project,
)
from app.services.task_service import (  # noqa: F401
    create_task,
    get_task,
    get_tasks_by_project,
    update_task_status,
)
