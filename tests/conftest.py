"""Select and verify the database before pytest imports the Flask application."""

import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError


def pytest_configure():
    """Connect to the test database before any test module loads wsgi."""
    test_uri = os.environ.get("TEST_DATABASE_URI")
    app_uri = os.environ.get("DATABASE_URI")

    if not test_uri and not app_uri:
        raise pytest.UsageError(
            "Set TEST_DATABASE_URI or DATABASE_URI before running tests."
        )

    try:
        if test_uri:
            target = make_url(test_uri)
            if app_uri:
                development = make_url(app_uri)
                if (
                    target.host == development.host
                    and (target.port or 5432) == (development.port or 5432)
                    and target.database == development.database
                    and target.database != "testdb"
                ):
                    raise pytest.UsageError(
                        "The test URI points to the application database."
                    )
        else:
            target = make_url(app_uri).set(database="testdb")

        if target.get_backend_name() != "postgresql" or not target.database:
            raise pytest.UsageError("Tests require a named PostgreSQL test database.")

        engine = create_engine(target)
        try:
            with engine.connect() as connection:
                actual = connection.scalar(text("SELECT current_database()"))
                if actual != target.database:
                    raise pytest.UsageError(
                        "PostgreSQL connected to an unexpected database."
                    )
        finally:
            engine.dispose()
    except SQLAlchemyError:
        raise pytest.UsageError(
            "Could not connect to the test database. Check its configuration."
        ) from None

    os.environ["DATABASE_URI"] = target.render_as_string(hide_password=False)
