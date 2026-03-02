"""
tests/conftest.py

Shared pytest fixtures for all service-layer tests.

Design:
  - A fresh Flask app instance is created per test session using TestingConfig.
  - The database schema is created once at session start.
  - Each test function gets a clean DB state via transaction rollback.
    This is faster than drop+recreate and keeps tests fully isolated.
"""

import pytest

from app import create_app
from app.extensions import db as _db


@pytest.fixture(scope="session")
def app():
    """
    Create a single Flask application instance for the entire test session.
    Uses TestingConfig → in-memory SQLite, TESTING=True.
    """
    flask_app = create_app("testing")

    with flask_app.app_context():
        _db.create_all()
        yield flask_app
        _db.drop_all()


@pytest.fixture(scope="function")
def db(app):
    """
    Provide a clean database state for each test function.

    A nested transaction is opened before each test and rolled back
    afterward — no data persists between tests, no schema recreation needed.
    """
    with app.app_context():
        connection = _db.engine.connect()
        transaction = connection.begin()

        # Bind the session to this connection so we roll back everything.
        _db.session.bind = connection

        yield _db

        _db.session.remove()
        transaction.rollback()
        connection.close()
