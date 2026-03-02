# coding_standards.md — Code Consistency and Style

Applies to all Python files in `backend/`. These standards are specifically calibrated to the Smart Task Manager's architecture and domain.

---

## File Organisation

Each file has one responsibility tied to one layer:

| File | Owns |
|---|---|
| `models/enums.py` | Enum definitions only |
| `models/project.py` | `Project` ORM model only |
| `models/task.py` | `Task` ORM model only |
| `schemas/project.py` | Project schemas only |
| `schemas/task.py` | Task schemas only |
| `validators/field_validators.py` | Reusable field validators only |
| `services/project_service.py` | Project domain logic only |
| `services/task_service.py` | Task domain logic only |
| `routes/project_routes.py` | Project HTTP routes only |
| `routes/task_routes.py` | Task HTTP routes only |
| `errors.py` | Exception classes + error handlers only |
| `logging_config.py` | Log configuration + `get_logger` only |
| `config.py` | Config classes + `config_map` only |
| `extensions.py` | Extension instances only |
| `app/__init__.py` | App factory only |

Adding a new resource (e.g. `Comment`) means new files in each layer — not appending to existing files.

---

## Naming Conventions

| Concept | Convention | Example |
|---|---|---|
| Service functions | `verb_noun` | `create_task`, `get_project`, `update_task_status` |
| Schema classes | `NounVerbSchema` | `TaskCreateSchema`, `ProjectResponseSchema` |
| Blueprint variables | `noun_bp` | `projects_bp`, `tasks_bp` |
| Exception classes | `NounVerbError` | `ProjectNotFoundError`, `InvalidTransitionError` |
| Enum members | `UPPER_SNAKE` | `TaskStatus.IN_PROGRESS` |
| Logger variable | `logger` (module-level) | `logger = get_logger(__name__)` |
| Config classes | `EnvironmentConfig` | `DevelopmentConfig`, `TestingConfig` |

---

## Enum Usage

- Always compare using enum members, never raw strings: `task.status == TaskStatus.DONE`.
- Always serialise using `.value`: `task.status.value` → `"DONE"`.
- Never construct enums from untrusted input without a try/except: `TaskStatus(raw_string)` raises `ValueError` on invalid input — handle it.
- Import enums from `app.models.enums` — never redefine them.

---

## Exception Usage

- Always raise a typed subclass of `DomainError` — never `raise Exception("...")`.
- Include the resource id in the message: `f"Task {task_id} not found."`.
- Do not catch `DomainError` in service functions and re-raise as a different type unless semantics genuinely change.
- Do not catch exceptions in routes — let them propagate to the centralized handlers in `errors.py`.

---

## Import Rules

- **Always import from the package root, not from submodules:**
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
- Routes import schemas from `app.schemas` and services from `app.services` only.
- `TYPE_CHECKING` guards are used for cross-model type hints to avoid circular imports.

---

## Testing Standards

- One test file per service module: `test_project_service.py`, `test_task_service.py`.
- Test functions named `test_<what>_<outcome>`: `test_create_task_success`, `test_invalid_transition_done_to_todo`.
- Every test function has a single-line docstring explaining its intent.
- Helper functions (`_make_project`, `_make_task`) reduce repetition without hiding behaviour.
- Use `pytest.raises(ExceptionType)` — never `try/except` in tests.
- Assert both the return value and its effect: check the returned object, then verify DB state where meaningful.
- No test may depend on another test's side effects — every test is self-contained via the `db` fixture.

---

## No Magic Values

- No hardcoded database URIs in application code — use `config.py`.
- No hardcoded status strings in service logic — use `TaskStatus` enum members.
- No hardcoded HTTP status codes in routes — use integer literals with a comment, or named constants.
- No numeric ID assumptions in tests — always use the returned object's `.id`.

---

## Commit Discipline

- One logical change per commit.
- If a business rule changes, the commit must include: the service change, the test change, and (if the exception type is new) the `errors.py` change.
- Do not commit with failing tests unless explicitly creating a failing-test-first workflow.
- Never commit with `print()` statements left in service or model code.
