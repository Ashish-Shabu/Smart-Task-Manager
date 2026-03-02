# agents.md — Operational Rules for AI Agents

This file defines operational rules for any AI agent (or automated tool) that generates or modifies code in this repository. Rules are binding. Non-compliance constitutes a contract violation, not a style preference.

---

## Before Modifying Code

1. **Identify the layer.** Determine which layer owns the change:
   - New field on a model → `models/`
   - New validation rule → `validators/` + `schemas/`
   - New business rule → `services/`
   - New endpoint → `routes/` (+ `schemas/` if new input shape, + `services/` if new logic)
   - New exception type → `errors.py`

2. **Confine the change.** A single rule change should touch exactly one service function and one test file. If you find yourself modifying routes AND schemas AND services for a single rule, stop — that is a signal the change is architectural, not incremental.

3. **Read the existing function before generating.** Never overwrite a service function without reading its current implementation. The idempotency guard and the `ALLOWED_TRANSITIONS` table are non-obvious; overwriting them silently is a critical failure mode.

---

## Layer Rules

### Routes
- Route functions must not contain `if` statements that evaluate business conditions.
- Routes may only import from `app.schemas` and `app.services` — never from `app.models` directly.
- Adding a new route requires: one new Blueprint function, one new schema (if the request shape is new), one new service function (if new logic is needed).

### Services
- Every new business rule must be implemented in a service function.
- Every new rule must raise a typed exception from `errors.py`.
- Never suppress a domain exception and return a default value instead.
- The `ALLOWED_TRANSITIONS` dict is the state machine. Do not implement transition logic outside of it.

### Schemas
- Do not add `@validates` methods that perform DB lookups.
- Do not add `@validates` methods that enforce state transition logic.
- Status transition validation is not a schema concern.

### Models
- Do not add methods to model classes that enforce business rules.
- Do not override `__setattr__` or use SQLAlchemy events to enforce transitions.
- `Mapped[]` and `mapped_column()` are required for all column declarations (SQLAlchemy 2.0).

---

## Testing Rules

- **Always add tests when changing business logic.** A service change with no accompanying test is incomplete.
- Test the service function directly — do not test via HTTP routes for domain rule coverage.
- For every new rule, write: one test that confirms the rule is enforced, one test that confirms the happy path still works.
- Do not mock the database. Use the in-memory SQLite fixture in `conftest.py`.

---

## Enum Rules

- Never add a new `TaskStatus` or `TaskPriority` value without:
  - Updating `ALLOWED_TRANSITIONS` in `task_service.py`.
  - Writing a test for every transition involving the new value.
  - Generating a DB migration.

---

## Idempotency

- Preserve the idempotent behavior of `update_task_status`: calling it with the current status must return the unchanged task without error. Do not remove the early-return guard.

---

## API Compatibility

- Do not remove or rename fields from response schemas — consumers depend on the shape.
- Adding new fields to response schemas is safe (additive, non-breaking).
- Do not change the HTTP status codes defined in the route and error handler layers.

---

## Clarity over Cleverness

- Prefer explicit `if/elif` over dynamic dispatch, `getattr`, or metaclass tricks.
- Prefer named constants over computed values for transition rules.
- If a function requires a comment to explain what it does, the function should be simpler — not the comment longer.
