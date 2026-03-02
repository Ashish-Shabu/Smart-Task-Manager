# Smart Task Manager

A small, production-grade task management backend built under strict architectural constraints. The goal of this project is not feature breadth — it is correctness, change resilience, and clear separation of concerns, evaluated as engineering discipline.

---

## Project Overview

**Smart Task Manager** allows users to create projects, attach tasks to them, and track task status through a defined state machine. It is a deliberately scoped system: two resources, strict business rules, no shortcuts.

### Problem it solves

Most task-management implementations scatter validation, business logic, and persistence concerns across layers. This makes them fragile — changing a single rule requires hunting across multiple files, and invalid states can slip through untested paths.

This project solves that by enforcing strict layer ownership. Every rule has exactly one home. Every invalid input is caught at the boundary closest to the caller, before it can reach the layer below.

### Why correctness over feature count

Small, well-structured systems are easier to reason about, extend, and verify. A system with two resources and 18 passing tests that enforce domain invariants is more trustworthy than one with ten features and inconsistent validation. This project optimises for that trustworthiness.

---

## System Architecture

```
HTTP Request
     │
     ▼
┌─────────────────────────────────────────┐
│  routes/           HTTP Binding Layer   │
│  schema.load(request.json)              │
│  call service → return schema.dump()    │
└─────────────────────┬───────────────────┘
                      │ validated dict
                      ▼
┌─────────────────────────────────────────┐
│  schemas/       Structural Validation   │
│  Marshmallow: types, required, enums,   │
│  non-empty strings, not-past dates      │
└─────────────────────┬───────────────────┘
                      │ clean data
                      ▼
┌─────────────────────────────────────────┐
│  services/          Domain Logic        │
│  Business rules, state transitions,     │
│  cross-entity guards, DB reads/writes   │
└─────────────────────┬───────────────────┘
                      │ ORM calls
                      ▼
┌─────────────────────────────────────────┐
│  models/           Persistence Layer    │
│  SQLAlchemy ORM, Enums, relationships   │
└─────────────────────┬───────────────────┘
                      │
                      ▼
          SQLite (dev) / PostgreSQL (prod)
```

### Supporting modules

| Module | Role |
|---|---|
| `extensions.py` | Bare `db = SQLAlchemy()` instance — no app context at import |
| `errors.py` | Domain exception hierarchy + Flask error handler registration |
| `logging_config.py` | Structured log format, `get_logger()` helper |
| `config.py` | `BaseConfig`, `DevelopmentConfig`, `TestingConfig`, `ProductionConfig` |
| `app/__init__.py` | `create_app(config_name)` — the only Flask app constructor |

### App factory pattern

`create_app()` constructs and returns a fully configured Flask instance. Nothing is created at module import time. This enables:
- Tests to spin up isolated app instances with `TestingConfig`.
- Multiple environments (dev, test, prod) without code changes.
- Extensions to remain unbound until `init_app(app)` is called explicitly.

### Centralised error handling

Domain exceptions raised in services propagate untouched through routes and are caught by Flask error handlers registered in `errors.py`. Every error response has the same shape:

```json
{"error": "Project 42 not found.", "code": 404}
```

HTTP codes: `400` validation, `404` not found, `409` invalid transition, `500` unexpected.

### Logging strategy

- All loggers acquired via `get_logger(__name__)` for consistent naming.
- Services log successful mutations at `INFO` level with relevant IDs.
- Unexpected errors are handled by the global `Exception` handler — routes never log raw tracebacks.
- Format: `timestamp | LEVEL | module | message`.

---

## Domain Model

### Project

| Field | Type | Constraints |
|---|---|---|
| `id` | Integer | Primary key |
| `name` | String(255) | Non-nullable, non-empty (enforced in schema) |
| `created_at` | DateTime | Auto-set to UTC now at creation |

### Task

| Field | Type | Constraints |
|---|---|---|
| `id` | Integer | Primary key |
| `project_id` | Integer | FK → `projects.id`, non-nullable |
| `title` | String(255) | Non-nullable, non-empty (enforced in schema) |
| `description` | Text | Nullable |
| `status` | TaskStatus enum | Default: `TODO` |
| `priority` | TaskPriority enum | Default: `MEDIUM` |
| `due_date` | DateTime | Nullable; cannot be in past at creation |
| `created_at` | DateTime | Auto-set at creation |
| `updated_at` | DateTime | Auto-updated on every ORM write |

### TaskStatus enum

`TODO` | `IN_PROGRESS` | `DONE`

### TaskPriority enum

`LOW` | `MEDIUM` | `HIGH`

### State machine

| From | To | Allowed |
|---|---|---|
| `TODO` | `IN_PROGRESS` | ✅ |
| `TODO` | `DONE` | ✅ |
| `TODO` | `TODO` | ✅ (idempotent no-op) |
| `IN_PROGRESS` | `DONE` | ✅ |
| `IN_PROGRESS` | `IN_PROGRESS` | ✅ (idempotent no-op) |
| `IN_PROGRESS` | `TODO` | ❌ `InvalidTransitionError` (409) |
| `DONE` | any | ❌ `InvalidTransitionError` (409) |

`DONE` is a terminal state with no permitted exits. Encoded in `ALLOWED_TRANSITIONS` dict in `task_service.py`.

---

## Business Rules Enforcement

### Why transition logic lives only in services

A route receives a request; a schema receives a data dict. Neither has access to the current persisted state — both see only what the caller sent. Only the service has both the stored record and the requested change simultaneously. Transition logic placed anywhere else is either untestable in isolation or bypassable by a different code path.

### How invalid states are prevented

Three independent checkpoints cooperate:

1. **Schema**: rejects strings not in `TaskStatus.values()` before the service is called.
2. **Service**: converts the string to a `TaskStatus` enum — a `ValueError` raises `ValidationFailedError`.
3. **`ALLOWED_TRANSITIONS`**: checks the `(current, requested)` pair — if not listed, raises `InvalidTransitionError`.

A bad status string can fail at step 1 or 2. A structurally valid but disallowed transition fails at step 3. There is no valid path that bypasses all three.

### Why schemas handle structure, not domain rules

Schemas fire on deserialization of incoming request data. They have no DB access and no session context. "Due date cannot be in the past" is a structural constraint answerable from the request alone — it belongs in a schema validator. "DONE tasks cannot transition" requires the current DB state — it belongs in a service.

### Why models contain no business logic

SQLAlchemy models are traversed during queries, migrations, admin tools, and fixtures — any context that accesses the DB. A rule inside a model method is silently bypassable via direct attribute assignment (`task.status = TaskStatus.TODO` bypasses any `set_status()` method). The service layer has no such bypass because it is the only sanctioned path to persistence.

---

## Change Resilience

### Adding a new field (`estimated_time`)

1. Add `estimated_time: Mapped[Optional[int]] = mapped_column(db.Integer, nullable=True)` to `models/task.py`.
2. Add `estimated_time = ma.fields.Integer(load_default=None, allow_none=True)` to `TaskCreateSchema` in `schemas/task.py`.
3. Add `estimated_time = ma.fields.Integer(dump_only=True, allow_none=True)` to `TaskResponseSchema`.
4. Generate and apply a DB migration.

**Files touched: 2 model file, 1 schema file, 1 migration. Routes, services, validators, tests for other rules: unchanged.**

### Modifying a transition rule

Example: allow `IN_PROGRESS → TODO`.

1. In `task_service.py`, add `TaskStatus.TODO` to the set for `TaskStatus.IN_PROGRESS` in `ALLOWED_TRANSITIONS`.
2. Update `test_invalid_transition_in_progress_to_todo` to expect success, or delete it if the transition is now unconditionally allowed.

**Files touched: 1 service file, 1 test file. Nothing else.**

### Adding a new rule (`DONE tasks cannot change priority`)

1. In `task_service.py`, add a new `update_task(task_id, data)` function with a guard:
   ```python
   if task.status == TaskStatus.DONE and "priority" in data:
       raise InvalidTransitionError("Priority of a DONE task cannot be changed.")
   ```
2. Add two tests: one confirming the guard fires, one confirming other updates still work.

**Files touched: 1 service file, 1 test file. Routes, schemas, models, other tests: unchanged.**

---

## Verification Strategy

### Test suite

18 service-layer tests across two files. All tests call service functions directly — no HTTP client, no mocks.

**`test_project_service.py` (6 tests)**
- Project creation and retrieval
- `ProjectNotFoundError` on missing id
- Successful deletion
- `ProjectHasTasksError` when tasks exist

**`test_task_service.py` (12 tests)**
- Task creation with defaults and full fields
- `ProjectNotFoundError` on invalid project reference
- All three valid transitions
- All three invalid transitions (including both DONE exits)
- Invalid status string → `ValidationFailedError`
- Idempotent same-status update returns unchanged task

### Test isolation

`TestingConfig` uses `sqlite:///:memory:`. Each test function runs inside a transaction that is rolled back after the test completes — no schema recreation, no cross-test contamination, 0.09s total runtime.

### Why no mocks

Tests use the real SQLAlchemy ORM against real SQLite. This catches:
- `nullable=False` violations at the DB level.
- Enum column mismatches caught by SQLAlchemy's type system.
- Relationship traversal bugs (`project.tasks`) that mock objects would hide.

### Regression protection

Every invalid transition has a named test. A future edit to `ALLOWED_TRANSITIONS` that widens it incorrectly will fail a specific test with a specific name — the failure is self-describing and localized.

---

## Observability

**Structured logging** — consistent format across all modules:
```
2026-03-01T20:09:02 | INFO     | app.services.task_service | Task created [id=3 title='Write tests' project_id=1]
```

**Centralised error mapping** — domain exceptions are raised in services and caught once, in `errors.py`. No route contains exception-handling logic.

**Consistent JSON errors** — every error response from every path returns:
```json
{"error": "<human-readable message>", "code": <http-status-int>}
```

This makes frontend error handling and API client integration predictable.

---

## AI Usage & Governance

### What AI was used for

Antigravity (Google DeepMind) generated first drafts of all backend modules: models, schemas, validators, services, routes, error handlers, config, and tests. It also generated all five governance documents.

### What was human-driven

- The layer separation strategy (separate files per resource per layer).
- The decision to exclude `status` from `TaskCreateSchema`.
- The `ALLOWED_TRANSITIONS` dict representation of the state machine.
- The `extensions.py` circular-import pattern.
- The decision not to cascade-delete at the DB level.
- The idempotency rule for same-status transitions.

### Key bug caught during verification

AI generated SQLAlchemy 1.x-style column annotations. SQLAlchemy 2.0 raises `MappedAnnotationError` for plain type hints in mapped classes. The test suite caught this at collection time. Both model files were migrated to `Mapped[T]` + `mapped_column()`.

### Governance files

Five documents at the project root define and constrain future AI and human contributions:

| File | Purpose |
|---|---|
| `ai_architecture_contract.md` | Layer ownership, prohibition rules, state machine ownership |
| `agents.md` | Operational rules for AI agents before editing code |
| `ai_rules.md` | Hard invariants, forbidden/required patterns, transition table |
| `coding_standards.md` | Naming, organisation, import, testing, commit standards |
| `ai_usage_report.md` | Transparent account of AI use, human review, bugs caught, risks |

---

## Tradeoffs & Limitations

| Limitation | Reason |
|---|---|
| No authentication | Out of scope for this assessment phase |
| No pagination | Not required for the current domain scale |
| SQLite for development | Zero-setup local dev; PostgreSQL required for production |
| No caching | Premature optimisation for this scale |
| No soft deletes | Deletion is blocked by domain rule; hard delete is simpler and sufficient |
| No status history / audit log | Not in scope; add an `AuditLog` model if required |
| Frontend not yet implemented | Planned; backend API is complete and ready to serve |

---

## Extension Strategy

### Adding a new resource (e.g., `Comment`)

1. `models/comment.py` — new `Comment` model, FK to `Task`.
2. `schemas/comment.py` — `CommentCreateSchema`, `CommentResponseSchema`.
3. `services/comment_service.py` — `create_comment`, `get_comments_for_task`.
4. `routes/comment_routes.py` — `comments_bp`, registered in `_register_blueprints()`.
5. `tests/test_comment_service.py` — service-layer tests.

No existing file changes except one line in `app/__init__.py`.

### Adding a new endpoint

1. Add a function to the appropriate Blueprint in `routes/`.
2. If the input shape is new — add a schema.
3. If the logic is new — add or extend a service function with a test.

### Switching to PostgreSQL

1. Set `DATABASE_URL=postgresql://user:pass@host:5432/dbname` in the environment.
2. `ProductionConfig` picks it up automatically.
3. Run `flask db upgrade` (once Flask-Migrate is added).
4. No application code changes required.

---

## How to Run

### Prerequisites

- Python 3.11+
- pip

### Install dependencies

```bash
cd "d:/Smart Task Manager"
pip install -r requirements.txt
```

### Run the Flask application

```bash
cd backend
set FLASK_ENV=development   # Windows
flask --app run run
```

Or directly:

```bash
python run.py
```

The API will be available at `http://127.0.0.1:5000`.

### Run tests

```bash
cd backend
python -m pytest tests/ -v
```

Expected output: **18 passed** in under 1 second.

### API endpoints

| Method | URL | Description |
|---|---|---|
| `POST` | `/api/projects` | Create a project |
| `GET` | `/api/projects/<id>` | Get a project |
| `DELETE` | `/api/projects/<id>` | Delete a project (no tasks) |
| `POST` | `/api/tasks` | Create a task |
| `GET` | `/api/tasks/<id>` | Get a task |
| `PATCH` | `/api/tasks/<id>/status` | Transition task status |
