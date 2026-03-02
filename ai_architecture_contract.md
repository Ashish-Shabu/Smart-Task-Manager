# AI Architecture Contract

This document defines the architectural constraints that any AI agent — or human contributor — must respect when modifying the Smart Task Manager backend. It reflects the system as implemented, not as aspirational design.

---

## System Architecture Overview

```
HTTP Request
    │
    ▼
routes/          ← HTTP binding only (Blueprint, request, jsonify)
    │  schema.load()
    ▼
schemas/         ← Structural validation only (Marshmallow)
    │  service call
    ▼
services/        ← ALL domain logic (business rules, state machine)
    │  ORM access
    ▼
models/          ← Persistence only (SQLAlchemy ORM, Mapped[], Enums)
    │
    ▼
Database (SQLite dev / PostgreSQL prod)
```

Supporting concerns:
- `extensions.py` — bare `db = SQLAlchemy()` instance (no app context)
- `errors.py` — domain exception hierarchy + Flask error handlers
- `logging_config.py` — structured log format, `get_logger()` helper
- `config.py` — environment configuration classes, no app imports
- `app/__init__.py` — app factory `create_app()`, wires all layers together

---

## Layer Ownership

### `models/` — Persistence Only

**Owns:** Column definitions, relationships, enum types, `__repr__`.  
**Does not own:** Business rules, validation logic, service calls, HTTP concerns.

Files: `enums.py`, `project.py`, `task.py`

Enums live here because they are the single source of truth for valid values. `TaskStatus` and `TaskPriority` are defined in `models/enums.py` and referenced everywhere else. Changing an enum value requires updating this file — and this file only — plus a DB migration.

### `schemas/` — Structural Validation Only

**Owns:** Marshmallow schema classes, field declarations, field-level validators.  
**Does not own:** DB queries, state transition decisions, service orchestration.

Files: `schemas/project.py`, `schemas/task.py`, `validators/field_validators.py`

Schemas validate that incoming data is structurally correct (right types, non-empty fields, enum membership, date format). They do not decide whether a transition is allowed — that requires knowing the current DB state, which schemas never have.

### `services/` — Domain Logic Only

**Owns:** All business rules, state transition enforcement, cross-entity guards, DB reads/writes.  
**Does not own:** HTTP concerns, JSON serialisation, schema instantiation.

Files: `services/project_service.py`, `services/task_service.py`

This is the only layer that enforces rules. The `ALLOWED_TRANSITIONS` dict in `task_service.py` is the authoritative state machine. No other file may implement transition logic.

### `routes/` — HTTP Binding Only

**Owns:** Blueprint declarations, URL rules, HTTP status codes, `schema.load()` and `schema.dump()` calls.  
**Does not own:** Any conditional business logic, DB access, state decisions.

Files: `routes/project_routes.py`, `routes/task_routes.py`

Every route function is a strict 3-line sequence: load → call service → dump. No `if` statements evaluating business conditions are permitted here.

---

## Explicit Prohibition Rules

| Location | Prohibited |
|---|---|
| `routes/` | Business logic, DB queries, direct model imports, transition checks |
| `schemas/` | DB access, service calls, state transition decisions |
| `models/` | Business rules, service imports, validation logic |
| `validators/` | Schema instantiation, model access, service calls |
| `config.py` | Imports from `app/`, application logic |
| Any module | Global mutable state, module-level Flask app instances |

---

## Enum Rules

- `TaskStatus` and `TaskPriority` are defined once in `models/enums.py`.
- All schema validators reference these enums by value (`member.value`).
- `task_service.ALLOWED_TRANSITIONS` uses enum members as keys and values — never raw strings.
- **Changing an enum member requires:** updating `enums.py`, updating `ALLOWED_TRANSITIONS` if a status changes, adding or updating DB migration, running full test suite.

---

## State Transition Ownership

The state machine lives exclusively in `services/task_service.py`:

```python
ALLOWED_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.TODO:        {TaskStatus.IN_PROGRESS, TaskStatus.DONE},
    TaskStatus.IN_PROGRESS: {TaskStatus.DONE},
}
```

`DONE` is a terminal state — it has no entry in `ALLOWED_TRANSITIONS`. Any transition out of `DONE` raises `InvalidTransitionError`.

**No other file may replicate or approximate this logic.**

---

## New Business Rules

When adding a new business rule:

1. Add it to the appropriate service function (or a new one).
2. Raise a typed domain exception from `errors.py`.
3. Register an error handler in `errors.py` if the exception type is new.
4. Write at minimum one passing test and one failing test in `tests/`.
5. Do not touch routes or schemas unless the HTTP interface changes.

---

## Logging Constraints

- Acquire loggers via `get_logger(__name__)` from `logging_config.py`.
- Services log domain events at `INFO` level after successful mutations.
- Unexpected errors are caught by the global handler in `errors.py` — do not log raw tracebacks in routes.
- Do not use `print()` anywhere in the codebase.

---

## App Factory Pattern

- `create_app(config_name)` in `app/__init__.py` is the only constructor for the Flask application.
- No module-level `app = Flask(__name__)` instances are permitted.
- Extensions are initialised via `ext.init_app(app)` — never constructed bound to an app directly.
- Tests call `create_app("testing")` per session; the DB is isolated via session-scoped fixtures and per-function transaction rollback.
