"""
schemas/task.py

Marshmallow schemas for the Task resource.

Responsibilities:
  - Validate and deserialise incoming request data (load).
  - Serialise outgoing model instances to JSON-safe dicts (dump).

Constraints:
  - No database access.
  - No service calls.
  - No business rule enforcement (transition logic lives in services/).
  - Enum fields accept string values on input and return string values on output.
"""

from __future__ import annotations

import marshmallow as ma

from app.models.enums import TaskPriority, TaskStatus
from app.validators import validate_non_empty_string, validate_not_past_date


def _enum_validator(enum_class):
    """
    Returns a Marshmallow validator that checks whether a string value
    is a valid member of the given Python enum.

    Defined as a factory so it can be reused for both TaskStatus and
    TaskPriority without duplicating logic.
    """
    valid_values = [member.value for member in enum_class]

    def _validate(value: str) -> None:
        if value not in valid_values:
            raise ma.ValidationError(
                f"Must be one of: {', '.join(valid_values)}."
            )

    return _validate


class TaskCreateSchema(ma.Schema):
    """
    Validates the request body when creating a new Task.

    - status is intentionally excluded: new tasks always start as TODO.
      Accepting status at creation would bypass the state machine.
    - due_date is optional but validated against the current time if provided.
    - priority defaults to MEDIUM if omitted.
    """

    project_id = ma.fields.Integer(required=True)

    title = ma.fields.String(
        required=True,
        validate=validate_non_empty_string,
    )

    description = ma.fields.String(
        load_default=None,
        allow_none=True,
    )

    priority = ma.fields.String(
        load_default=TaskPriority.MEDIUM.value,
        validate=_enum_validator(TaskPriority),
    )

    due_date = ma.fields.DateTime(
        load_default=None,
        allow_none=True,
        validate=validate_not_past_date,
        format="iso",
    )


class TaskUpdateStatusSchema(ma.Schema):
    """
    Validates the request body when updating a Task's status.

    Only 'status' is accepted — all other fields are ignored.
    Transition validity (e.g. DONE → TODO is forbidden) is NOT checked here;
    that logic belongs exclusively in the service layer.
    """

    status = ma.fields.String(
        required=True,
        validate=_enum_validator(TaskStatus),
    )


class TaskResponseSchema(ma.Schema):
    """
    Serialises a Task model instance for API responses.
    All fields are dump_only — this schema is never used for loading.
    Enum fields are serialised as their string value for JSON compatibility.
    """

    id = ma.fields.Integer(dump_only=True)
    project_id = ma.fields.Integer(dump_only=True)
    title = ma.fields.String(dump_only=True)
    description = ma.fields.String(dump_only=True, allow_none=True)
    status = ma.fields.Method("get_status", dump_only=True)
    priority = ma.fields.Method("get_priority", dump_only=True)
    due_date = ma.fields.DateTime(dump_only=True, allow_none=True, format="iso")
    created_at = ma.fields.DateTime(dump_only=True, format="iso")
    updated_at = ma.fields.DateTime(dump_only=True, format="iso")

    def get_status(self, obj) -> str:
        """Return the string value of the TaskStatus enum member."""
        return obj.status.value if isinstance(obj.status, TaskStatus) else obj.status

    def get_priority(self, obj) -> str:
        """Return the string value of the TaskPriority enum member."""
        return obj.priority.value if isinstance(obj.priority, TaskPriority) else obj.priority
