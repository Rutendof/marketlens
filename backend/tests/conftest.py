"""Integration tests run against a separate `<db>_test` database on the configured server.

It is created on first use and migrated with Alembic, so tests also exercise the real migrations.
Every table is truncated between tests.
"""
from pathlib import Path

import pytest
from alembic import command
from fastapi.testclient import TestClient
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.db import Base, get_db
from app.main import app
from app.services.ingestion import import_faostat
from tests.factories import sample_rows, write_file

BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def engine():
    url = make_url(settings.database_url)
    test_url = url.set(database=f"{url.database}_test")

    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": test_url.database})
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    admin.dispose()

    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", test_url.render_as_string(hide_password=False))
    command.upgrade(config, "head")

    test_engine = create_engine(test_url)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def db_engine(engine):
    # Reference tables seeded by migrations (countries) are kept.
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables if t.name != "countries")
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} CASCADE"))
    return engine


@pytest.fixture
def client(db_engine, tmp_path):
    """API client over a database loaded with `sample_rows()`."""
    import_faostat(db_engine, write_file(tmp_path / "sample.csv", sample_rows()), max_rejected_share=0.5)
    Session = sessionmaker(bind=db_engine)

    def override():
        with Session() as session:
            yield session

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()
