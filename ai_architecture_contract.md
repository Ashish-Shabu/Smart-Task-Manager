# AI Architecture Contract

This document defines architectural constraints for any AI agent or human contributor modifying the Smart Task Manager. It reflects the system as implemented.

**GitHub:** [Ashish-Shabu/Smart-Task-Manager](https://github.com/Ashish-Shabu/Smart-Task-Manager)

---

## System Architecture Overview

```
Frontend (React/Vite :5173)
    │  axios via src/services/api.js
    │  baseURL: http://localhost:5000/api
    ▼
routes/       ← HTTP binding only
schemas/      ← Structural validation only
services/     ← ALL domain logic (single source of truth)
models/       ← Persistence only
Database      ← SQLite (dev) / PostgreSQL (prod)
```

Supporting: `extensions.py` · `errors.py` · `logging_config.py` · `config.py` · `app/__init__.py`

---

## Layer Ownership

### `models/` — Persistence Only

Owns: Column definitions, relationships, enum types, `__repr__`.  
Files: `enums.py`, `project.py`, `task.py`

All columns must use `Mapped[T]` + `mapped_column()` (SQLAlchemy 2.0).  
Enums are defined once in `enums.py` — the single source of valid values.

### `schemas/` — Structural Validation Only

Owns: Marshmallow schema classes, field declarations, field-level validators.  
Files: `schemas/project.py`, `schemas/task.py`, `validators/field_validators.py`

Validates that incoming data is structurally correct. Never performs DB queries or transition decisions.

### `services/` — Domain Logic Only

Owns: All business rules, state transitions, cross-entity guards, all DB reads/writes.  
Files: `services/project_service.py`, `services/task_service.py`

`ALLOWED_TRANSITIONS` in `task_service.py` is the authoritative state machine. No other file may implement transition logic.

### `routes/` — HTTP Binding Only

Owns: Blueprint declarations, URL rules, HTTP status codes, `schema.load()` and `schema.dump()`.  
Files: `routes/project_routes.py`, `routes/task_routes.py`

Every route is a 3-line sequence: `load → call service → dump`. No `if` statements evaluating business conditions.

### `frontend/src/services/api.js` — HTTP Client Configuration Only

Owns: Axios instance, `baseURL` definition.  
Never contains: business logic, validation rules, state machine checks.

---

## Prohibition Rules

| Location | Prohibited |
|---|---|
| `routes/` | Business logic, direct DB queries, model imports, transition checks |
| `schemas/` | DB access, service calls, state transition decisions |
| `models/` | Business rules, service imports, validation logic |
| `frontend/` | Status transition enforcement, name validation, domain rule duplication |
| `config.py` | Imports from `app/`, application logic |
| Any module | Global mutable state, module-level `Flask()` instances |

---

## Enum Rules

- Defined once in `models/enums.py` — never redefined elsewhere.
- `task_service.ALLOWED_TRANSITIONS` uses enum members as keys/values — never raw strings.
- Adding an enum value requires: updating `enums.py`, updating `ALLOWED_TRANSITIONS`, adding tests for all new transitions, generating a DB migration.

---

## State Transition Ownership

The state machine lives exclusively in `services/task_service.py`:

```python
ALLOWED_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.TODO:        {TaskStatus.IN_PROGRESS, TaskStatus.DONE},
    TaskStatus.IN_PROGRESS: {TaskStatus.DONE},
}
```

`DONE` is terminal — absent from keys. Any exit from `DONE` raises `InvalidTransitionError`.  
Same-status transitions are idempotent (early return, no error).

---

## New Business Rules Protocol

1. Add to the appropriate service function (or create a new one).
2. Raise a typed domain exception from `errors.py`.
3. Register an error handler if the exception type is new.
4. Write at minimum: one passing test, one failing test.
5. Do not touch routes or schemas unless the HTTP interface changes.

---

## Logging Constraints

- `get_logger(__name__)` only — never `print()`.
- Services log at `INFO` after successful mutations with relevant IDs.
- Raw tracebacks are never logged in routes — the global handler in `errors.py` owns that.

---

## App Factory

- `create_app(config_name)` is the only Flask constructor.
- No module-level `app = Flask(__name__)`.
- Extensions initialised via `ext.init_app(app)` inside `create_app()`.
- Tests call `create_app("testing")` with in-memory SQLite + transaction rollback isolation.

---

## Frontend Contract

- All backend calls go through `src/services/api.js` — never raw `fetch` or direct `axios` calls in components.
- `baseURL` is defined once in `api.js` — not duplicated in page components.
- Backend error messages (`err.response.data.error`) are displayed as-is — pages do not rephrase them.
- No business rule logic in frontend components — all validation is backend-enforced.
