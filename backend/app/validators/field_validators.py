"""
validators/field_validators.py

Reusable field-level validator functions for use in Marshmallow schemas.

Rules for this module:
  - No database access.
  - No service calls.
  - No imports from models, services, or routes.
  - Each function raises marshmallow.ValidationError on failure and
    returns None on success (Marshmallow convention).
"""

from __future__ import annotations

from datetime import datetime, timezone

from marshmallow import ValidationError


def validate_non_empty_string(value: str) -> None:
    """
    Reject strings that are empty or contain only whitespace.

    Used on fields like Project.name and Task.title where a blank
    value is semantically invalid even if the DB column allows a string.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("Field must be a non-empty string.")


def validate_not_past_date(value: datetime) -> None:
    """
    Reject datetime values that are earlier than the current UTC moment.

    Applied to Task.due_date at creation time.
    The check uses UTC explicitly to avoid timezone-naive comparison bugs.
    """
    if not isinstance(value, datetime):
        raise ValidationError("Field must be a valid datetime.")

    # Normalise to UTC-aware for a consistent comparison.
    now_utc = datetime.now(timezone.utc)

    # If the incoming value is naive (no tzinfo), treat it as UTC.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    if value < now_utc:
        raise ValidationError("Due date cannot be in the past.")
