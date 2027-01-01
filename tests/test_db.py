"""Startup configuration: db.py reads DATABASE_URL and connects once."""

import importlib.util

import dotenv
import psycopg
import pytest

from conftest import SRC_DIR, FakeConnection

pytestmark = pytest.mark.unit


@pytest.fixture
def load_db(monkeypatch):
    """Execute src/db/db.py as a fresh module with .env loading disabled."""
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *a, **k: False)

    def _load():
        spec = importlib.util.spec_from_file_location("db_under_test", SRC_DIR / "db" / "db.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    return _load


@pytest.mark.advanced
def test_connects_with_url_and_autocommit(load_db, monkeypatch):
    seen = {}

    def connect(url, **kwargs):
        seen.update(url=url, **kwargs)
        return FakeConnection()

    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@h:5432/d")
    monkeypatch.setattr(psycopg, "connect", connect)

    load_db()

    assert seen == {"url": "postgresql://u:p@h:5432/d", "autocommit": True}


@pytest.mark.advanced
def test_missing_database_url_exits_with_message(load_db, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(SystemExit, match="DATABASE_URL is not set"):
        load_db()


@pytest.mark.advanced
def test_connection_failure_exits_with_message(load_db, monkeypatch):
    def connect(url, **kwargs):
        raise psycopg.OperationalError("password authentication failed")

    monkeypatch.setenv("DATABASE_URL", "postgresql://u:wrong@h:5432/d")
    monkeypatch.setattr(psycopg, "connect", connect)

    with pytest.raises(SystemExit, match="CANNOT CONNECT TO DATABASE: password authentication failed"):
        load_db()
