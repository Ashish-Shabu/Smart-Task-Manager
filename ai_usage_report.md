# ai_usage_report.md — AI Usage Transparency Report

**Project:** Smart Task Manager  
**AI Tool:** Antigravity (Google DeepMind)  
**Report Date:** 2026-03-01  

---

## What AI Was Used For

### Scaffolding and Boilerplate
AI generated the initial folder structure, `__init__.py` re-export files, and config class hierarchy. These are high-volume, low-risk outputs — the pattern is well-established and the content is deterministic.

### First-Draft Implementation
AI produced first drafts of all backend modules: models, schemas, validators, services, routes, error handlers, logging config, and app factory. These drafts were reviewed before integration.

### Test Generation
AI generated all 18 service-layer tests based on explicit requirements. Test names, docstrings, assertions, and fixture wiring were all generated and then reviewed for coverage correctness and intent clarity.

### Governance Documentation
AI generated this file and the four companion governance documents (`ai_architecture_contract.md`, `agents.md`, `ai_rules.md`, `coding_standards.md`) based on the actual implemented architecture. No invented layers or aspirational features were included.

---

## What Was Manually Reviewed and Modified

### SQLAlchemy 2.0 Migration
The single most important human catch in this project. AI initially generated models using plain Python type hints:

```python
# AI-generated (incorrect for SQLAlchemy 2.0)
id: int = db.Column(db.Integer, primary_key=True)
tasks: List["Task"] = db.relationship("Task", back_populates="project")
```

SQLAlchemy 2.0's Annotated Declarative Table form raises `MappedAnnotationError` for these. The tests caught the failure at collection time. The fix required migrating all model columns to `Mapped[]` + `mapped_column()`:

```python
# Corrected
id: Mapped[int] = mapped_column(primary_key=True)
tasks: Mapped[List["Task"]] = relationship("Task", back_populates="project")
```

This was identified from the pytest error output, not from AI review. The fix was applied to both `project.py` and `task.py`.

### User-Driven Idempotency Addition
The business decision that same-status updates (e.g. `IN_PROGRESS → IN_PROGRESS`) should be allowed as a no-op was made by the developer, not AI. The guard was added manually:

```python
if new_status == current_status:
    return task
```

A corresponding test (`test_idempotent_status_update_allowed`) was then requested and generated.

### SAEnum Column Naming
The user added `name="task_status"` and `native_enum=False` to the `SAEnum` column definitions. AI's initial output used an anonymous enum; the user's refinement ensures named constraints in PostgreSQL and cross-DB compatibility.

### Comment Correction
One comment in `task.py` referenced `server_default` inaccurately. The user corrected it to describe the actual `onupdate` behavior. AI-generated comments are optimistic — they should always be reviewed against the actual code behavior.

---

## What Was Human-Driven Architecturally

- The decision to separate `enums.py`, `project.py`, `task.py` in `models/` rather than a single `models.py` — initiated by the developer before any AI output.
- The decision not to implement cascade deletes at the DB level and instead enforce the "project with tasks cannot be deleted" rule in the service layer — a deliberate domain choice.
- The decision that `status` must not be settable at task creation (excluded from `TaskCreateSchema`) — explicitly specified by the developer.
- The `ALLOWED_TRANSITIONS` dict constant as the state machine representation — chosen for readability over a method-based or matrix approach.
- The `extensions.py` pattern for breaking circular imports — a known Flask best practice applied deliberately.

---

## Risks of AI-Generated Code

### Risk 1: Version-Incompatible API Usage
AI generates code targeting the most common pattern for a library — which may be outdated. In this project, AI targeted SQLAlchemy's imperative mapping style from 1.x, which breaks under 2.0's declarative annotation system. **Mitigation:** Running tests immediately after generation. The failure was surfaced in 0.09s.

### Risk 2: Silent Rule Bypass
AI, if not given explicit constraints, may implement a business rule in the wrong layer (e.g. a transition check in a model method or a schema validator). This would appear to work but would be bypassable by any code that doesn't go through that path. **Mitigation:** The layering rules in `ai_architecture_contract.md` exist precisely to prevent this, and service-layer tests verify rule enforcement regardless of entry point.

### Risk 3: Comment Drift
AI often writes aspirational or inaccurate comments that describe intent rather than behavior. The `server_default` comment in `task.py` was an example — it referenced a feature that wasn't actually used. **Mitigation:** Code review of all docstrings and inline comments before merge.

### Risk 4: Test Confidence Without Coverage
AI can produce tests that look comprehensive but miss edge cases (e.g. not testing `IN_PROGRESS → TODO` as a backward transition, only `DONE → *` as a terminal state). **Mitigation:** Developer-specified test names were provided explicitly, ensuring all transition combinations were covered.

---

## How Automated Tests Mitigate AI Risk

All 18 tests run against the real SQLAlchemy ORM with an in-memory database. They verify:
- That domain exceptions are raised (not swallowed or returned as values).
- That DB state changes are correct (not just that functions return without error).
- That the state machine has no undeclared exits (every invalid transition is a separate test).

A future AI modification to `task_service.py` that accidentally widens the transition table will break a specific, named test — the failure is localized and self-describing.

---

## How Architectural Constraints Prevent AI Drift

The four governance files serve as a prompt-engineering layer for future AI interactions:

- `ai_architecture_contract.md` — tells AI which layer owns which responsibility.
- `agents.md` — tells AI what operational steps to follow before editing.
- `ai_rules.md` — gives AI explicit forbidden/required code patterns it can check against.
- `coding_standards.md` — tells AI how to name, organise, and test what it generates.

When these files are included in context for a future AI session, they reduce the probability of layer violations, missing tests, and wrong-API usage. They do not eliminate risk — they make drift observable and correctable.

---

## Summary Assessment

AI was used as a high-throughput code generation tool under explicit human-defined architectural constraints. Every output was reviewed, tested, and in two cases corrected before integration. The architectural decisions that matter most — layer separation, state machine design, domain exception ownership, test isolation strategy — were human-driven. AI accelerated implementation without driving design.
