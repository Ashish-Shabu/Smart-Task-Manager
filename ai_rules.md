# ai_rules.md — Invariants and Prohibitions

This file enumerates hard invariants, forbidden patterns, and required patterns for the Smart Task Manager codebase. These are checkable rules, not guidelines.

---

## Architectural Invariants

These conditions must be true at all times:

1. `create_app()` in `app/__init__.py` is the only entry point for constructing a Flask application. No module-level `Flask()` instance exists.
2. `db = SQLAlchemy()` in `extensions.py` is the only SQLAlchemy instance. It is unbound until `db.init_app(app)` is called inside `create_app()`.
3. All domain exceptions inherit from `DomainError` defined in `errors.py`.
4. All error responses are JSON with keys `error` (string) and `code` (integer). No route returns a plain string error.
5. `TaskStatus` and `TaskPriority` are the only source of valid values for task status and priority. Raw string comparisons against status/priority values are forbidden.
6. `ALLOWED_TRANSITIONS` in `task_service.py` is the authoritative state machine. It is the only place where transition validity is determined.
7. The `DONE` state has no outgoing transitions. This is enforced by the absence of a `TaskStatus.DONE` key in `ALLOWED_TRANSITIONS` and the explicit early check in `update_task_status`.
8. Route functions contain no `if` statement that evaluates a business condition.
9. Schema `load()` is called in routes before any service function is called. Service functions receive already-validated data.
10. Tests call service functions directly. Route-level HTTP tests are not used to verify business rules.

---

## Forbidden Patterns

```python
# FORBIDDEN: Business logic in a route
@tasks_bp.patch("/<int:task_id>/status")
def update_status(task_id):
    if task.status == "DONE":      # ← forbidden
        return jsonify({"error": "..."}), 409

# FORBIDDEN: DB query in a route
@projects_bp.get("/<int:project_id>")
def get_project(project_id):
    project = Project.query.get(project_id)  # ← forbidden

# FORBIDDEN: Transition logic in a schema
class TaskUpdateStatusSchema(ma.Schema):
    @ma.validates("status")
    def validate_transition(self, value):
        if current_task.status == "DONE":  # ← forbidden (no DB access here)
            raise ma.ValidationError(...)

# FORBIDDEN: Business rule in a model method
class Task(db.Model):
    def set_status(self, new_status):
        if self.status == TaskStatus.DONE:  # ← forbidden
            raise InvalidTransitionError(...)

# FORBIDDEN: Raw string status comparison in services
if task.status == "DONE":   # ← use TaskStatus.DONE
if new_status == "TODO":    # ← use TaskStatus.TODO

# FORBIDDEN: Module-level app instance
app = Flask(__name__)       # ← only inside create_app()

# FORBIDDEN: Hardcoded DB URI in application code
SQLALCHEMY_DATABASE_URI = "sqlite:///mydb.db"  # ← only in config.py
```

---

## Required Patterns

```python
# REQUIRED: Acquire loggers via get_logger
from app.logging_config import get_logger
logger = get_logger(__name__)

# REQUIRED: Raise typed domain exceptions
raise ProjectNotFoundError(f"Project {project_id} not found.")

# REQUIRED: Validate with Marshmallow before calling service
data = schema.load(request.get_json(silent=True) or {})
result = service_fn(data)

# REQUIRED: Use Mapped[] annotations in all model columns (SQLAlchemy 2.0)
id: Mapped[int] = mapped_column(primary_key=True)
name: Mapped[str] = mapped_column(db.String(255), nullable=False)

# REQUIRED: Use enum members, not string values, in service logic
if current_status == TaskStatus.DONE:
if new_status not in ALLOWED_TRANSITIONS.get(current_status, set()):

# REQUIRED: All new tests use the db fixture from conftest.py
def test_something(db):
    project = create_project({"name": "Test"})
    ...
```

---

## State Machine Invariants

| From | To | Allowed |
|---|---|---|
| `TODO` | `IN_PROGRESS` | ✅ |
| `TODO` | `DONE` | ✅ |
| `TODO` | `TODO` | ✅ (idempotent, no-op) |
| `IN_PROGRESS` | `DONE` | ✅ |
| `IN_PROGRESS` | `IN_PROGRESS` | ✅ (idempotent, no-op) |
| `IN_PROGRESS` | `TODO` | ❌ `InvalidTransitionError` |
| `DONE` | any | ❌ `InvalidTransitionError` |

Idempotent same-status updates return the unchanged task and do not raise an error. This is intentional — enforced by an early-return guard in `update_task_status`.

---

## DB Portability Requirements

- `TestingConfig` uses `sqlite:///:memory:` — zero filesystem setup, fully isolated.
- `DevelopmentConfig` uses `sqlite:///smart_task_manager.db` — persistent, no Postgres required locally.
- `ProductionConfig` reads `DATABASE_URL` from the environment — must be a PostgreSQL URI.
- `native_enum=False` on all `SAEnum` columns ensures columns work as `VARCHAR` with a `CHECK` constraint on SQLite and as a native `ENUM` type on PostgreSQL — the same migration works on both.
- No raw SQL is written anywhere. All queries use SQLAlchemy ORM — DB-engine-independent.

---

## Error-Handling Consistency

- Every domain exception that can be raised in a service has a corresponding `@app.errorhandler` in `errors.py`.
- HTTP status codes are assigned at the error handler, not at the route.
- Error responses always contain `{"error": "<message>", "code": <int>}`.
- The catch-all `Exception` handler returns `500` and a generic message — never an internal stack trace.

---

## Logging Consistency

- All loggers are named after their module: `get_logger(__name__)`.
- Successful mutations are logged at `INFO` level in service functions.
- Unexpected errors are not logged in routes — the global handler owns that.
- Log messages identify relevant IDs: `"Task created [id=%s]"`.
- `print()` is never used in application code.
