"""
run.py — Application entry point for local development.

Creates the Flask app using DevelopmentConfig and starts the built-in
dev server. For production, use a WSGI server (e.g. gunicorn) instead.
"""

from app import create_app

app = create_app("development")

if __name__ == "__main__":
    # Creates all DB tables if they don't exist (dev convenience only).
    # In production, use Flask-Migrate / Alembic for schema management.
    from app.extensions import db
    with app.app_context():
        db.create_all()

    app.run(host="0.0.0.0", port=5000, debug=True)
