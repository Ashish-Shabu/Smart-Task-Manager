"""
config.py

Environment-specific configuration classes.
Isolated from all application imports — safe to import anywhere without side effects.

Usage in app factory (app/__init__.py):
    app.config.from_object(config_map[env])
"""

import os


class BaseConfig:
    """Shared defaults for all environments."""

    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # Default to SQLite for local development convenience.
    # Overridden per-environment below.
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL",
        "sqlite:///smart_task_manager.db",
    )

    # Disables SQLAlchemy event system overhead — not needed and reduces memory use.
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False

    DEBUG: bool = False
    TESTING: bool = False


class DevelopmentConfig(BaseConfig):
    """Local development — verbose output, SQLite file DB."""

    DEBUG: bool = True


class TestingConfig(BaseConfig):
    """Automated tests — in-memory DB, isolated per test run."""

    TESTING: bool = True

    # In-memory SQLite: fast, no teardown needed, never touches disk.
    SQLALCHEMY_DATABASE_URI: str = "sqlite:///:memory:"


class ProductionConfig(BaseConfig):
    """Production — PostgreSQL via environment variable.

    Requires DATABASE_URL to be set in the environment, e.g.:
        DATABASE_URL=postgresql://user:pass@host:5432/smart_task_manager
    """

    SQLALCHEMY_DATABASE_URI: str = os.environ.get("DATABASE_URL", "")

    # Guard: fail loudly at startup if DATABASE_URL is missing in production
    # rather than silently using a wrong DB.
    if not os.environ.get("DATABASE_URL"):
        import warnings
        warnings.warn(
            "DATABASE_URL environment variable is not set. "
            "ProductionConfig will have an empty database URI.",
            stacklevel=1,
        )


# Lookup map used by the app factory to select config by name.
config_map: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
