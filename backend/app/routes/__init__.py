# routes/__init__.py
# Public re-exports for route blueprints.
# The app factory imports from here via _register_blueprints().

from app.routes.project_routes import projects_bp  # noqa: F401
from app.routes.task_routes import tasks_bp         # noqa: F401
