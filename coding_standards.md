# coding_standards.md — Code Consistency and Style

Applies to all Python files in `backend/` and JavaScript files in `frontend/src/`.

**GitHub:** [Ashish-Shabu/Smart-Task-Manager](https://github.com/Ashish-Shabu/Smart-Task-Manager)

---

## File Organisation

One file, one responsibility, one layer.

### Backend

| File | Owns |
|---|---|
| `models/enums.py` | Enum definitions only |
| `models/project.py` | `Project` ORM model |
| `models/task.py` | `Task` ORM model |
| `schemas/project.py` | Project schemas |
| `schemas/task.py` | Task schemas |
| `validators/field_validators.py` | Reusable field validators |
| `services/project_service.py` | Project domain logic |
| `services/task_service.py` | Task domain logic |
| `routes/project_routes.py` | Project HTTP routes |
| `routes/task_routes.py` | Task HTTP routes |
| `errors.py` | Exception classes + error handlers |
| `logging_config.py` | Log config + `get_logger` |
| `config.py` | Config classes + `config_map` |
| `extensions.py` | Extension instances |
| `app/__init__.py` | App factory only |

### Frontend

| File | Owns |
|---|---|
| `src/services/api.js` | Axios instance + baseURL |
| `src/pages/ProjectsPage.jsx` | Projects + tasks UI |
| `src/components/` | Reusable UI components (future) |
| `src/App.jsx` | Root component only |
| `src/main.jsx` | React entry point only |

---

## Naming Conventions

### Backend

| Concept | Convention | Example |
|---|---|---|
| Service functions | `verb_noun` | `create_task`, `get_all_projects` |
| Schema classes | `NounVerbSchema` | `TaskCreateSchema`, `ProjectResponseSchema` |
| Blueprint variables | `noun_bp` | `projects_bp`, `tasks_bp` |
| Exception classes | `NounVerbError` | `ProjectNotFoundError`, `InvalidTransitionError` |
| Enum members | `UPPER_SNAKE` | `TaskStatus.IN_PROGRESS` |
| Logger | `logger` (module-level) | `logger = get_logger(__name__)` |
| Config classes | `EnvironmentConfig` | `DevelopmentConfig`, `TestingConfig` |

### Frontend

| Concept | Convention | Example |
|---|---|---|
| Components/pages | `PascalCase.jsx` | `ProjectsPage.jsx` |
| Service files | `camelCase.js` | `api.js` |
| State variables | `camelCase` | `selectedProjectId`, `taskTitle` |
| Handler functions | `handle + Action` | `handleCreateProject`, `handleUpdateStatus` |

---

## Enum Usage (Python)

- Compare with members: `task.status == TaskStatus.DONE` — never `task.status == "DONE"`.
- Serialise with `.value`: `task.status.value` → `"DONE"`.
- Never construct from untrusted input without try/except: `TaskStatus(raw)` raises `ValueError`.
- Import from `app.models.enums` — never redefine.

---

## Exception Usage (Python)

- Always raise a typed subclass of `DomainError`.
- Include the resource id: `f"Task {task_id} not found."`.
- Do not catch `DomainError` in service functions and re-raise as a different type unless semantics genuinely change.
- Do not catch exceptions in routes — let them reach `errors.py`.

---

## Import Rules (Python)

Import from package root — not from submodules externally:

```python
# Correct
from app.models import Project, Task, TaskStatus
from app.schemas import TaskCreateSchema
from app.services import create_task, get_task

# Incorrect
from app.models.task import Task
from app.schemas.task import TaskCreateSchema
```

- Models import `db` from `app.extensions` only.
- Services import models from `app.models` only.
- Routes import from `app.schemas` and `app.services` only.

---

## Import Rules (JavaScript)

```javascript
// Correct — use the configured instance
import api from "../services/api";
api.get("/projects")

// Incorrect — bypasses base URL and future interceptors
import axios from "axios";
axios.get("http://localhost:5000/api/projects")
```

---

## Testing Standards (Python)

- One test file per service: `test_project_service.py`, `test_task_service.py`.
- Function names: `test_<what>_<outcome>` — `test_create_task_success`.
- Every function has a single-line docstring.
- Use `pytest.raises(ExceptionType)` — never `try/except` in tests.
- Assert return value AND DB state where meaningful.
- No test may depend on another test's side effects — `db` fixture guarantees isolation.

---

## No Magic Values

- No hardcoded DB URIs in app code — use `config.py`.
- No hardcoded status strings in service logic — use `TaskStatus` members.
- No numeric ID assumptions in tests — use returned `.id`.
- No hardcoded `http://localhost:5000` in components — use `api.js`.

---

## Commit Discipline

- One logical change per commit.
- A business rule change commit must include: service change + test change + (if new exception type) `errors.py` change.
- Do not commit with failing tests.
- Do not commit `print()` statements in service or model code.
