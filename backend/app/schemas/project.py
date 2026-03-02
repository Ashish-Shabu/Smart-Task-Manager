"""
schemas/project.py

Marshmallow schemas for the Project resource.

Responsibilities:
  - Validate and deserialise incoming request data (load).
  - Serialise outgoing model instances to JSON-safe dicts (dump).

Constraints:
  - No database access.
  - No service calls.
  - No business rule enforcement.
"""

from __future__ import annotations

import marshmallow as ma

from app.validators import validate_non_empty_string


class ProjectCreateSchema(ma.Schema):
    """
    Validates the request body when creating a new Project.
    Only 'name' is accepted on input — all other fields are server-managed.
    """

    name: ma.fields.String = ma.fields.String(
        required=True,
        validate=validate_non_empty_string,
        metadata={"description": "Display name of the project. Must be non-empty."},
    )


class ProjectResponseSchema(ma.Schema):
    """
    Serialises a Project model instance for API responses.
    All fields are dump_only — this schema is never used for loading.
    """

    id = ma.fields.Integer(dump_only=True)
    name = ma.fields.String(dump_only=True)
    created_at = ma.fields.DateTime(dump_only=True, format="iso")
