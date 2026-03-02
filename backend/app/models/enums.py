"""
models/enums.py

Defines domain enumerations for Task status and priority.
These are pure Python enums — no SQLAlchemy dependency here.
SQLAlchemy Enum columns in task.py reference these types.
"""

import enum


class TaskStatus(enum.Enum):
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"


class TaskPriority(enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
