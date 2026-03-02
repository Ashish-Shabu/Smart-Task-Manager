# ai_usage_report.md — AI Usage Transparency Report

**Project:** Smart Task Manager  
**AI Tool:** Antigravity (Google DeepMind)  
**Report Date:** 2026-03-02  
**GitHub:** [Ashish-Shabu/Smart-Task-Manager](https://github.com/Ashish-Shabu/Smart-Task-Manager)

---

## What AI Was Used For

### Scaffolding and Boilerplate
Initial folder structure, `__init__.py` re-export files, config class hierarchy, stub files. High-volume, low-risk — pattern is well-established and content deterministic.

### Backend Implementation
First drafts of all backend modules: models, schemas, validators, services, routes, error handlers, logging config, app factory, `run.py`. All drafts reviewed before integration.

### Frontend Scaffold
Vite React project structure, `api.js` axios instance, `ProjectsPage.jsx` with project listing, task listing, create project/task forms, and inline status updates.

### Test Generation
All 18 service-layer tests: fixtures, test functions, assertions, `pytest.raises` patterns. Test names and coverage requirements were explicitly specified by the developer.

### Governance and Documentation
All five governance documents and `README.md` — generated from the actual implemented architecture. No invented layers or aspirational features.

### Developer Tooling
`dev.py` single-terminal launcher, `start.bat`, `start.ps1`.

---

## What Was Manually Reviewed and Modified

### SQLAlchemy 2.0 Migration
AI generated models using SQLAlchemy 1.x column annotations:

```python
# AI-generated (incorrect for SQLAlchemy 2.0)
id: int = db.Column(db.Integer, primary_key=True)
tasks: List["Task"] = db.relationship("Task", back_populates="project")
```

SQLAlchemy 2.0's Annotated Declarative Table raises `MappedAnnotationError` for plain type hints. Tests caught this at collection time (0.09s). Fix:

```python
id: Mapped[int] = mapped_column(primary_key=True)
tasks: Mapped[List["Task"]] = relationship("Task", back_populates="project")
```

Applied to both `project.py` and `task.py`.

### Idempotency Rule (Human Decision)
The business decision that same-status updates (`IN_PROGRESS → IN_PROGRESS`) should be a silent no-op was made by the developer. AI added the guard when explicitly instructed:

```python
if new_status == current_status:
    return task
```

A test was then generated to cover this case.

### SAEnum Column Naming
Developer added `name="task_status"` and `native_enum=False` to `SAEnum` column definitions for named PostgreSQL constraints and cross-DB portability. AI's initial output used anonymous enums.

### Comment Correction
AI comment in `task.py` referenced `server_default` inaccurately. Corrected by the developer to reflect actual `onupdate` behavior.

---

## What Was Human-Driven Architecturally

- **Phase sequencing** — the strict phase-by-phase build discipline (no code before structure, no routes before services, etc.).
- **Layer separation** — separate files per resource per layer decided before any AI output.
- **`ALLOWED_TRANSITIONS` as state machine** — explicit dict constant chosen over method-based or matrix approaches for readability.
- **`status` excluded from `TaskCreateSchema`** — tasks always start as `TODO`; developer specified this constraint explicitly.
- **No cascade deletes** — "project with tasks cannot be deleted" is a service-layer rule, not a DB constraint.
- **`extensions.py` circular-import pattern** — deliberate Flask best practice applied from the start.
- **GET /projects and GET /tasks/project/<id>** — developer identified the missing list endpoints needed for frontend integration; AI implemented on instruction.

---

## Risks Identified and Mitigated

| Risk | Example in this project | Mitigation |
|---|---|---|
| Version-incompatible API usage | SQLAlchemy 1.x annotations | Tests caught `MappedAnnotationError` immediately |
| Silent rule bypass (wrong layer) | Potential transition check in schema | Architecture contract + service-layer tests verify enforcement |
| Comment drift | `server_default` vs `onupdate` mismatch | Human code review of all docstrings |
| Test confidence without coverage | Missing `IN_PROGRESS → TODO` test | Developer specified all transition pairs explicitly |
| Frontend rule duplication | Transition validation in dropdown | Frontend shows all statuses; backend enforces all transitions |

---

## How Tests Mitigate AI Risk

All 18 tests hit real SQLAlchemy with in-memory SQLite. They verify:
- Domain exceptions are raised (not swallowed).
- DB state changes are correct (not just no-error returns).
- Every invalid transition has a dedicated failing test.

A future AI edit that widens `ALLOWED_TRANSITIONS` incorrectly will fail a specific named test.

---

## How Governance Files Prevent AI Drift

| File | Effect |
|---|---|
| `ai_architecture_contract.md` | Defines layer ownership — AI cannot claim ignorance of where a rule belongs |
| `agents.md` | Operational checklist — AI reads this before touching code |
| `ai_rules.md` | Forbidden/required patterns with code examples — machine-checkable |
| `coding_standards.md` | Naming, import discipline, test standards |

When these files are in context for future AI sessions, layer violations become observable at review rather than discovered at runtime.

---

## Summary

AI was used as a high-throughput generation tool under explicit human-defined architectural constraints. Every output was reviewed. Two categories of output required correction: SQLAlchemy version incompatibility (caught by tests) and an inaccurate comment (caught by human review). All architectural decisions — layer strategy, state machine design, exception ownership, test isolation — were human-driven. AI accelerated implementation; it did not drive design.
