# Smart Task Manager

A full-stack task management system built to strict architectural constraints. Optimised for **correctness, change resilience, and clear layer ownership** — not feature breadth.

**GitHub:** [Ashish-Shabu/Smart-Task-Manager](https://github.com/Ashish-Shabu/Smart-Task-Manager)

---

## Project Overview

**Smart Task Manager** lets users create projects, attach tasks, and track task status through an enforced state machine. Two resources, strict business rules, no shortcuts.

### Problem it solves

Most task-management implementations scatter validation, business logic, and persistence across layers — making them fragile to change. This project enforces strict layer ownership so every rule has exactly one home and every invalid input is caught at the correct boundary.

### Why correctness over feature count

A system with two resources and 18 passing tests that enforce domain invariants is more trustworthy than one with ten features and inconsistent validation.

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


Frontend (React + Vite)
  src/services/api.js  ←  axios instance (baseURL: /api)
  src/pages/ProjectsPage.jsx  ←  list, create, task mgmt
```

### Supporting backend modules

| Module | Role |
|---|---|
| `extensions.py` | Bare `db = SQLAlchemy()` — no app context at import |
| `errors.py` | Domain exception hierarchy + Flask error handlers |
| `logging_config.py` | Structured log format, `get_logger()` helper |
| `config.py` | `BaseConfig`, `DevelopmentConfig`, `TestingConfig`, `ProductionConfig` |
| `app/__init__.py` | `create_app(config_name)` — the only Flask app constructor |

### App factory pattern

`create_app()` constructs and returns a fully configured Flask instance. Nothing is created at import time. Enables test isolation, multi-environment support, and clean extension initialisation.

### Centralised error handling

Domain exceptions propagate from services through routes to registered error handlers in `errors.py`. All error responses share the same shape:

```json
{"error": "Project 42 not found.", "code": 404}
```

HTTP codes: `400` validation · `404` not found · `409` invalid transition · `500` unexpected.

### Logging

- All loggers: `get_logger(__name__)`.
- Services log mutations at `INFO` with relevant IDs.
- Format: `timestamp | LEVEL | module | message`.

---

## Domain Model

### Project

| Field | Type | Constraints |
|---|---|---|
| `id` | Integer | Primary key |
| `name` | String(255) | Non-nullable, non-empty (schema) |
| `created_at` | DateTime | Auto-set UTC |

### Task

| Field | Type | Constraints |
|---|---|---|
| `id` | Integer | Primary key |
| `project_id` | Integer | FK → `projects.id`, non-nullable |
| `title` | String(255) | Non-nullable, non-empty (schema) |
| `description` | Text | Nullable |
| `status` | TaskStatus | Default: `TODO` |
| `priority` | TaskPriority | Default: `MEDIUM` |
| `due_date` | DateTime | Nullable; not in past at creation |
| `created_at` | DateTime | Auto-set |
| `updated_at` | DateTime | Auto-updated on write |

### Enums

`TaskStatus`: `TODO` | `IN_PROGRESS` | `DONE`  
`TaskPriority`: `LOW` | `MEDIUM` | `HIGH`

### State machine

| From | To | Allowed |
|---|---|---|
| `TODO` | `IN_PROGRESS` | ✅ |
| `TODO` | `DONE` | ✅ |
| `TODO` | `TODO` | ✅ idempotent |
| `IN_PROGRESS` | `DONE` | ✅ |
| `IN_PROGRESS` | `IN_PROGRESS` | ✅ idempotent |
| `IN_PROGRESS` | `TODO` | ❌ 409 |
| `DONE` | any | ❌ 409 |

`DONE` is terminal. Enforced exclusively by `ALLOWED_TRANSITIONS` in `task_service.py`.

---

## Business Rules Enforcement

- **Transition logic lives only in services** — routes and schemas have no current DB state; only the service can compare stored vs requested status.
- **Three validation checkpoints**: schema rejects bad status strings → service converts to enum → `ALLOWED_TRANSITIONS` checks the pair. No valid path bypasses all three.
- **Schemas handle structure, not domain rules** — schemas have no DB access. "Not in past" is answerable from the request; "DONE can't transition" requires DB state.
- **Models contain no business logic** — ORM attributes are bypassable via direct assignment; rules are only enforceable in the service layer.

---

## Change Resilience

| Change | Files touched |
|---|---|
| Add new field (`estimated_time`) | `models/task.py`, `schemas/task.py`, migration |
| Allow `IN_PROGRESS → TODO` | `task_service.py`, 1 test |
| New rule (DONE tasks lock priority) | `task_service.py`, 1 test |
| Add new resource (`Comment`) | 1 model, 1 schema, 1 service, 1 route, 1 test file |
| Switch to PostgreSQL | Set `DATABASE_URL` env var — zero code changes |

---

## Verification Strategy

18 service-layer tests — direct function calls, no HTTP, no mocks.

**`test_project_service.py` (6):** create, get, get-not-found, delete, delete-not-found, delete-with-tasks error.

**`test_task_service.py` (12):** create with defaults, create with full fields, invalid project, get-not-found, 3 valid transitions, 3 invalid transitions, bad status string, idempotent update.

**Isolation:** In-memory SQLite + per-test transaction rollback. Runtime: ~0.14s.

**Why no mocks:** Real ORM catches nullable violations, enum mismatches, and relationship bugs that mocks silently pass.

---

## Observability

```
2026-03-02T07:32:39 | INFO | app.services.task_service | Task created [id=1 title='Fix bug' project_id=1]
```

Every error response: `{"error": "...", "code": N}` — predictable for frontend and API clients.

---

## AI Usage & Governance

Antigravity (Google DeepMind) generated first drafts of all backend modules, tests, frontend scaffold, and governance documents. Human-driven decisions: layer separation strategy, `ALLOWED_TRANSITIONS` design, idempotency rule, `extensions.py` circular-import pattern, cascade-delete rejection.

**Key bug caught:** AI used SQLAlchemy 1.x column annotations. Tests caught `MappedAnnotationError` at collection; both model files migrated to `Mapped[T]` + `mapped_column()`.

Five governance files constrain future AI contributions:

| File | Purpose |
|---|---|
| `ai_architecture_contract.md` | Layer ownership, prohibition rules |
| `agents.md` | Operational rules before editing code |
| `ai_rules.md` | Hard invariants, forbidden/required patterns |
| `coding_standards.md` | Naming, import, testing, commit standards |
| `ai_usage_report.md` | Transparent AI usage account |

---

## Tradeoffs & Limitations

| Limitation | Reason |
|---|---|
| No authentication | Out of scope |
| No pagination | Not required at this scale |
| SQLite for dev | Zero setup; PostgreSQL for production |
| No caching | Premature optimisation |
| No soft deletes | Hard delete blocked by service rule is sufficient |
| Minimal frontend | Functional; not production-styled |

---

## How to Run

### Prerequisites

- Python 3.11+ and `pip`
- Node.js 18+ and `npm`

### Install

```bash
# Backend
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

### Start both servers (single terminal)

```bash
python dev.py
```

Backend → `http://localhost:5000`  
Frontend → `http://localhost:5173`

Press `Ctrl+C` to stop both.

### Reset the database

```bash
del backend\smart_task_manager.db
```

The database is recreated automatically on next start.

### Run tests

```bash
cd backend
python -m pytest tests/ -v
```

Expected: **18 passed** in < 1 second.

### API endpoints

| Method | URL | Description |
|---|---|---|
| `GET` | `/api/projects` | List all projects |
| `POST` | `/api/projects` | Create a project |
| `GET` | `/api/projects/<id>` | Get a project |
| `DELETE` | `/api/projects/<id>` | Delete a project (must have no tasks) |
| `POST` | `/api/tasks` | Create a task |
| `GET` | `/api/tasks/<id>` | Get a task |
| `GET` | `/api/tasks/project/<id>` | List tasks for a project |
| `PATCH` | `/api/tasks/<id>/status` | Transition task status |
