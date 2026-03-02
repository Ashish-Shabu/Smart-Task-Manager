"""
logging_config.py

Configures structured application logging.
Called once by the app factory after the app is created.

All other modules acquire loggers via:
    from app.logging_config import get_logger
    logger = get_logger(__name__)
"""

import logging
import sys
from typing import Optional


def configure_logging(app_debug: bool = False) -> None:
    """
    Set up a consistent log format for the entire application.

    Uses StreamHandler → stdout so logs are captured by process supervisors
    (Docker, gunicorn, systemd) without file-permission concerns.
    """
    level = logging.DEBUG if app_debug else logging.INFO

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)

    # Avoid duplicate handlers if configure_logging is called more than once
    # (e.g. during tests that create multiple app instances).
    if not root.handlers:
        root.addHandler(handler)


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Convenience wrapper — returns a named logger.

    Usage:
        logger = get_logger(__name__)
        logger.info("Task created", extra={"task_id": task.id})
    """
    return logging.getLogger(name)
