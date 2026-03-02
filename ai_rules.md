# ai_rules.md — Invariants and Prohibitions

Hard invariants, forbidden patterns, and required patterns for the Smart Task Manager.

**GitHub:** [Ashish-Shabu/Smart-Task-Manager](https://github.com/Ashish-Shabu/Smart-Task-Manager)

---

## Architectural Invariants

1. `create_app()` in `app/__init__.py` is the only Flask application constructor. No module-level `Flask()`.
2. `db = SQLAlchemy()` in `extensions.py` is the only SQLAlchemy instance.
3. All domain exceptions inherit from `DomainError` in `errors.py`.
4. All error responses are JSON: `{"error": "...", "code": N}`. No plain string errors.
5. `TaskStatus` and `TaskPriority` are the only source of valid values — no raw string comparisons.
6. `ALLOWED_TRANSITIONS` in `task_service.py` is the authoritative state machine.
7. `DONE` has no outgoing transitions — absent from `ALLOWED_TRANSITIONS` keys.
8. Same-status updates are idempotent (early return, no error, no DB write).
9. Route functions contain no `if` statement evaluating a business condition.
10. `schema.load()` is called in routes before any service function.
11. Tests call service functions directly — never via HTTP client for domain rule coverage.
12. All API calls in the frontend go through `src/services/api.js` only.

---

## Forbidden Patterns

```python
# FORBIDDEN: Business logic in a route
@tasks_bp.patch("/<int:task_id>/status")
def update_status(task_id):
    if task.status == "DONE":          # ← forbidden
        return jsonify({"error": "..."}), 409

# FORBIDDEN: DB query in a route
project = Project.query.get(project_id)  # ← forbidden in routes

# FORBIDDEN: Transition logic in a schema
@ma.validates("status")
def validate_transition(self, value):
    if current_task.status == "DONE":  # ← forbidden (no DB access in schemas)
        raise ma.ValidationError(...)

# FORBIDDEN: Business rule in a model method
class Task(db.Model):
    def set_status(self, new_status):
        if self.status == TaskStatus.DONE:  # ← forbidden
            raise InvalidTransitionError(...)

# FORBIDDEN: Raw string status comparison
if task.status == "DONE":        # ← use TaskStatus.DONE
if new_status == "TODO":         # ← use TaskStatus.TODO

# FORBIDDEN: Module-level app instance
app = Flask(__name__)            # ← only inside create_app()

# FORBIDDEN: Frontend business rule check
if (currentStatus === "DONE") {  // ← forbidden; backend enforces this
  alert("Cannot transition");
}

# FORBIDDEN: Direct axios call bypassing api.js
import axios from "axios";
axios.get("http://localhost:5000/api/projects")  // ← use the api instance
```

---

## Required Patterns

```python
# REQUIRED: Logger acquisition
from app.logging_config import get_logger
logger = get_logger(__name__)

# REQUIRED: Typed domain exceptions
raise ProjectNotFoundError(f"Project {project_id} not found.")

# REQUIRED: Schema load before service call (in routes)
data = schema.load(request.get_json(silent=True) or {})
result = service_fn(data)

# REQUIRED: SQLAlchemy 2.0 column annotations in all models
id: Mapped[int] = mapped_column(primary_key=True)
name: Mapped[str] = mapped_column(db.String(255), nullable=False)

# REQUIRED: Enum members, not string values, in service logic
if current_status == TaskStatus.DONE:
if new_status not in ALLOWED_TRANSITIONS.get(current_status, set()):

# REQUIRED: db fixture in all tests
def test_something(db):
    project = create_project({"name": "Test"})
```

```javascript
// REQUIRED: All API calls via the configured instance
import api from "../services/api";
api.get("/projects").then(...)

// REQUIRED: Surface backend error messages directly
const message = err.response?.data?.error ?? "Request failed.";
setError(message);
```

---

## State Machine Invariants

| From | To | Allowed |
|---|---|---|
| `TODO` | `IN_PROGRESS` | ✅ |
| `TODO` | `DONE` | ✅ |
| `TODO` | `TODO` | ✅ idempotent no-op |
| `IN_PROGRESS` | `DONE` | ✅ |
| `IN_PROGRESS` | `IN_PROGRESS` | ✅ idempotent no-op |
| `IN_PROGRESS` | `TODO` | ❌ `InvalidTransitionError` 409 |
| `DONE` | any | ❌ `InvalidTransitionError` 409 |

---

## DB Portability

- `TestingConfig`: `sqlite:///:memory:` — zero filesystem setup.
- `DevelopmentConfig`: `sqlite:///smart_task_manager.db` — delete file to reset.
- `ProductionConfig`: reads `DATABASE_URL` from environment — must be PostgreSQL.
- `native_enum=False` on all `SAEnum` columns — works as VARCHAR+CHECK on SQLite, native ENUM on PostgreSQL.
- No raw SQL anywhere — ORM queries only.

---

## Error-Handling Consistency

- Every service exception has a corresponding `@app.errorhandler` in `errors.py`.
- HTTP codes are assigned at the error handler, not at the route.
- Responses always: `{"error": "<message>", "code": <int>}`.
- The catch-all `Exception` handler returns `500` with a generic message — no internal traceback.

---

## Logging Consistency

- Loggers named after module: `get_logger(__name__)`.
- Successful mutations logged at `INFO` with IDs: `"Task created [id=%s]"`.
- No logging in routes — global handler owns unexpected errors.
- `print()` never used in application code.
