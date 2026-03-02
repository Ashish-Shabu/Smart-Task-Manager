"""
extensions.py

Holds Flask extension instances that are initialised without an app context.
This breaks the circular import: models import db, app factory imports models.

Usage in app factory (app/__init__.py):
    from app.extensions import db
    db.init_app(app)
"""

from flask_sqlalchemy import SQLAlchemy

db: SQLAlchemy = SQLAlchemy()
