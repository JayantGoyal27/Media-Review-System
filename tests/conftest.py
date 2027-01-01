"""Shared fixtures for the Media Review System test suite.

The application connects to PostgreSQL (at import time) and Redis. Every test
replaces those with in-memory fakes, so no real database, cache, log file or
session file is touched.
"""

import fnmatch
import logging
import os
import sys
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from string.templatelib import Template

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
DATA_DIR = SRC_DIR / "data"


# ---------------------------------------------------------------------------
# Fake PostgreSQL
# ---------------------------------------------------------------------------

def sql_text(query):
    """Return the SQL text of a plain string or a t-string Template."""
    if isinstance(query, Template):
        return "{}".join(query.strings)
    return query


class FakeCursor:
    def __init__(self, rows=None):
        self.rows = list(rows or [])
        self.executemany_calls = []

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return list(self.rows)

    def executemany(self, query, params_seq):
        self.executemany_calls.append((query, list(params_seq)))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeConnection:
    """Stands in for a psycopg.Connection.

    ``responses`` is a list consumed in order: each ``execute`` pops the next
    item. An item may be a list of rows, or an Exception instance to raise.
    When the list is empty, ``execute`` returns an empty cursor.
    """

    def __init__(self, responses=None, responder=None):
        self.responses = list(responses or [])
        self.responder = responder
        self.calls = []
        self.transactions = 0
        self.rollbacks = 0
        self.cursors = []
        self.closed = False

    def execute(self, query, params=None):
        self.calls.append((query, params))
        if self.responder is not None:
            item = self.responder(query, params)
            if isinstance(item, Exception):
                raise item
            return FakeCursor(item)
        if self.responses:
            item = self.responses.pop(0)
            if isinstance(item, Exception):
                raise item
            return FakeCursor(item)
        return FakeCursor()

    @contextmanager
    def transaction(self):
        self.transactions += 1
        try:
            yield
        except Exception:
            self.rollbacks += 1
            raise

    def cursor(self):
        cur = FakeCursor()
        self.cursors.append(cur)
        return cur

    # ``with psycopg.connect(...) as conn`` used by bulk-review threads
    def __enter__(self):
        return self

    def __exit__(self, exc_type, *exc):
        if exc_type is not None:
            self.rollbacks += 1
        self.closed = True
        return False

    def sql(self, index):
        return sql_text(self.calls[index][0])


class FakeAsyncCursor:
    def __init__(self, rows=None):
        self.rows = list(rows or [])

    async def fetchone(self):
        return self.rows[0] if self.rows else None


class FakeAsyncConnection:
    def __init__(self, responder):
        self.responder = responder
        self.calls = []

    async def execute(self, query, params=None):
        self.calls.append((query, params))
        result = self.responder(params)
        if isinstance(result, Exception):
            raise result
        return FakeAsyncCursor(result)


class FakeAsyncPool:
    """Stands in for psycopg_pool.AsyncConnectionPool.

    ``responder(params)`` returns rows (or an Exception) for each INSERT.
    By default every insert "succeeds" and returns a new id.
    """

    def __init__(self, responder=None):
        self._next_id = 100
        self.responder = responder or self._default_responder
        self.conn = FakeAsyncConnection(lambda params: self.responder(params))
        self.opened = 0
        self.closed = 0

    def _default_responder(self, params):
        self._next_id += 1
        return [(self._next_id,)]

    @asynccontextmanager
    async def connection(self):
        yield self.conn

    async def __aenter__(self):
        self.opened += 1
        return self

    async def __aexit__(self, *exc):
        self.closed += 1
        return False


# ---------------------------------------------------------------------------
# Fake Redis
# ---------------------------------------------------------------------------

class FakeRedis:
    """Minimal in-memory Redis supporting the commands the app uses."""

    def __init__(self):
        self.data = {}
        self.ttl = {}
        self.fail_with = None

    def _check(self):
        if self.fail_with is not None:
            raise self.fail_with

    def get(self, key):
        self._check()
        return self.data.get(key)

    def set(self, key, value, ex=None):
        self._check()
        self.data[key] = str(value)
        self.ttl[key] = ex
        return True

    def getex(self, key, ex=None):
        self._check()
        if key in self.data and ex is not None:
            self.ttl[key] = ex
        return self.data.get(key)

    def delete(self, *keys):
        self._check()
        removed = 0
        for key in keys:
            if key in self.data:
                del self.data[key]
                self.ttl.pop(key, None)
                removed += 1
        return removed

    def scan_iter(self, match="*"):
        self._check()
        return [k for k in list(self.data) if fnmatch.fnmatchcase(k, match)]


# ---------------------------------------------------------------------------
# Import the application with fakes in place
# ---------------------------------------------------------------------------

def _import_app_safely():
    import dotenv
    import psycopg

    os.environ["DATABASE_URL"] = "postgresql://test:test@localhost:5432/test"

    real_file_handler = logging.FileHandler
    real_load_dotenv = dotenv.load_dotenv
    real_connect = psycopg.connect

    # customlogging opens LOGS.log at import; db.py loads .env and connects.
    logging.FileHandler = lambda *a, **k: logging.NullHandler()
    dotenv.load_dotenv = lambda *a, **k: False
    psycopg.connect = lambda *a, **k: FakeConnection()
    try:
        sys.path.insert(0, str(ROOT_DIR))
        import src.customlogging as customlogging  # noqa: F401
        import src.db.db as db  # noqa: F401
    finally:
        logging.FileHandler = real_file_handler
        dotenv.load_dotenv = real_load_dotenv
        psycopg.connect = real_connect


_import_app_safely()

# Keep console output clean: the app prints errors itself.
logging.getLogger("media_review").handlers = [logging.NullHandler()]
logging.getLogger("media_review").propagate = True


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

DB_MODULES = (
    "src.mediafactory.mediaFactory",
    "src.reviewfactory.reviewFactory",
    "src.auth.user",
    "src.services.notification",
    "src.services.recommendation",
)


@pytest.fixture
def db(monkeypatch):
    """One FakeConnection shared by every module that uses ``db.connection``."""
    import importlib

    conn = FakeConnection()
    for name in DB_MODULES:
        monkeypatch.setattr(importlib.import_module(name), "conn", conn)
    return conn


@pytest.fixture
def fake_redis(monkeypatch):
    import src.auth.auth as auth
    import src.db.redis_cache as redis_cache
    import src.reviewfactory.reviewFactory as reviewFactory

    fake = FakeRedis()
    for module in (redis_cache, auth, reviewFactory):
        monkeypatch.setattr(module, "redis_client", fake)
    return fake


def review_responder(known_media, existing_reviews=()):
    """Build a FakeConnection responder that answers insert_review's queries.

    known_media: {media_id: name}; existing_reviews: {(userid, mediaid), ...}
    """
    existing = set(existing_reviews)

    def respond(query, params):
        text = sql_text(query)
        if "SELECT name FROM media" in text:
            mid = params[0]
            return [(known_media[mid],)] if mid in known_media else []
        if "SELECT id FROM reviews" in text:
            uid, mid = (i.value for i in query.interpolations)
            return [(1,)] if (uid, mid) in existing else []
        return []

    return respond


class ThreadConnections:
    def __init__(self):
        self.created = []
        self.responder = review_responder({})
        self.urls = []


@pytest.fixture
def thread_connections(monkeypatch):
    """Patch psycopg.connect used by bulk-review threads."""
    import src.reviewfactory.threading_reviews as threading_reviews

    tc = ThreadConnections()

    def _connect(url, *args, **kwargs):
        conn = FakeConnection(responder=tc.responder)
        tc.urls.append(url)
        tc.created.append(conn)
        return conn

    monkeypatch.setattr(threading_reviews.psycopg, "connect", _connect)
    return tc


@pytest.fixture
def session_dir(tmp_path, monkeypatch):
    """Redirect ~/.media-review session files into a temp folder."""
    monkeypatch.delenv("MEDIA_SESSION_FILE", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return tmp_path / ".media-review"


@pytest.fixture
def write_file(tmp_path):
    def _write(name, content, encoding="utf-8"):
        path = tmp_path / name
        path.write_text(content, encoding=encoding, newline="")
        return path

    return _write


@pytest.fixture
def dataset_reviews_path():
    return DATA_DIR / "reviews_3.csv"


@pytest.fixture
def logs(caplog):
    caplog.set_level(logging.INFO, logger="media_review")
    return caplog
