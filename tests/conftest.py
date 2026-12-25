"""Shared fixtures for the Media Review System test suite.

The application connects to PostgreSQL and Redis; every test replaces those
with in-memory fakes, so no real database, cache, or project file is touched.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"


def _import_logger_without_writing_log_file():
    # customlogging opens LOGS.log in the CWD at import time; swap the file
    # handler for a NullHandler so the test run never writes to disk.
    real_file_handler = logging.FileHandler
    logging.FileHandler = lambda *args, **kwargs: logging.NullHandler()
    try:
        import customlogging  # noqa: F401
    finally:
        logging.FileHandler = real_file_handler


_import_logger_without_writing_log_file()


class FakeCursor:
    def __init__(self, rows=None):
        self.rows = list(rows or [])

    async def fetchone(self):
        return self.rows[0] if self.rows else None

    async def fetchall(self):
        return list(self.rows)


class FakePool:
    """Stands in for psycopg_pool.AsyncConnectionPool."""

    def __init__(self, conn):
        self.conn = conn
        self.opened = 0

    @asynccontextmanager
    async def connection(self):
        yield self.conn

    async def __aenter__(self):
        self.opened += 1
        return self

    async def __aexit__(self, *exc_info):
        return False


@pytest.fixture
def make_cursor():
    return FakeCursor


@pytest.fixture
def fake_conn():
    conn = MagicMock(name="conn")
    conn.execute = AsyncMock(return_value=FakeCursor())
    return conn


@pytest.fixture
def fake_pool(fake_conn):
    return FakePool(fake_conn)


@pytest.fixture
def use_fake_pool(monkeypatch, fake_pool):
    """Patch the module-level ``pool`` imported by the given modules."""

    def _apply(*modules):
        for module in modules:
            monkeypatch.setattr(module, "pool", fake_pool)
        return fake_pool

    return _apply


@pytest.fixture
def write_file(tmp_path):
    def _write(name, content, encoding="utf-8"):
        path = tmp_path / name
        path.write_text(content, encoding=encoding, newline="")
        return path

    return _write


@pytest.fixture
def known_reviews_csv(write_file):
    """Reviews for 11214 (4,5,3,4 -> 4.00) and 11253 (5,4 -> 4.50)."""
    return write_file(
        "reviews.csv",
        "11214,4,\"Upbeat and catchy\"\n"
        "11214,5,\"Instant favourite\"\n"
        "11214,3,\"Bit repetitive\"\n"
        "11214,4,\"Solid vocals\"\n"
        "11253,5,\"Brilliant finale\"\n"
        "11253,4,\"Great pacing\"\n",
    )


@pytest.fixture
def dataset_reviews_path():
    return SRC_DIR / "reviews_3.csv"
