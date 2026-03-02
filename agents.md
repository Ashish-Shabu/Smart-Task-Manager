# agents.md — Operational Rules for AI Agents

Operational rules for any AI agent editing code in this repository. Rules are binding.

**GitHub:** [Ashish-Shabu/Smart-Task-Manager](https://github.com/Ashish-Shabu/Smart-Task-Manager)

---

## Before Modifying Code

1. **Identify the layer.** Determine which single layer owns the change:
   - New DB field → `models/`
   - New validation rule → `validators/` + `schemas/`
   - New business rule → `services/`
   - New endpoint → `routes/` (+ schema if new input shape, + service if new logic)
   - New exception type → `errors.py`
   - New frontend API call → `src/services/api.js` + page component (no logic in api.js)

2. **Confine the change.** A single rule change should touch exactly one service function and one test file. Modifying routes + schemas + services for a single rule is a signal the change is architectural.

3. **Read before generating.** Never overwrite a service function without reading it. `ALLOWED_TRANSITIONS` and the idempotency guard are non-obvious — overwriting them silently is a critical failure mode.

---

## Layer Rules

### Routes
- No `if` statements evaluating business conditions.
- Only import from `app.schemas` and `app.services` — never from `app.models` directly.

### Services
- Every business rule lives in a service function.
- Every rule raises a typed exception from `errors.py`.
- Never suppress a domain exception and return a default.
- `ALLOWED_TRANSITIONS` is the state machine — no transition logic outside it.

### Schemas
- No `@validates` methods with DB lookups.
- No transition logic of any kind.

### Models
- No business rule methods.
- All columns: `Mapped[T]` + `mapped_column()` (SQLAlchemy 2.0 — non-negotiable).

### Frontend
- All API calls via the `api` instance from `src/services/api.js`.
- No business rule validation in components — backend is the enforcer.
- Display `err.response?.data?.error` directly — do not rephrase backend errors.

---

## Testing Rules

- Every service change includes an accompanying test change.
- Test service functions directly — not via HTTP.
- New rule → one test confirming enforcement, one confirming happy path.
- Do not mock the database. Use the `db` fixture from `conftest.py`.
- Do not add frontend validation as a substitute for backend tests.

---

## Enum Rules

Never add a `TaskStatus` or `TaskPriority` value without:
1. Updating `ALLOWED_TRANSITIONS` in `task_service.py`.
2. Writing tests for all transitions involving the new value.
3. Generating a DB migration.

---

## Idempotency

Preserve the idempotent `update_task_status` guard:
```python
if new_status == current_status:
    return task
```
Do not remove this. Do not convert it to an error.

---

## API Compatibility

- Do not remove or rename response schema fields — consumers depend on the shape.
- Adding fields is safe (additive). Removing or renaming is breaking.
- Do not change HTTP status codes already assigned in routes and error handlers.

---

## Clarity over Cleverness

- Explicit `if/elif` over dynamic dispatch or metaclass tricks.
- Named constants over computed values for transition rules.
- A function that needs a long comment to explain itself should be simpler, not better-commented.
