"""End-to-end CLI runs of main.py, including error handling and exit codes."""

import runpy

import psycopg
import pytest
import redis

import src.auth.auth as auth
import src.db.db as db_module
import src.mediafactory.mediaFactory as mediaFactory
from conftest import FakeAsyncPool
from src.mediafactory.mediaFactory import MediaFactory
from src.reviewfactory.reviewFactory import reviewFactory

pytestmark = pytest.mark.integration


@pytest.fixture
def run_cli(monkeypatch, capsys):
    """Run ``python main.py <argv>`` in-process; return (exit_code, stdout)."""
    def _run(*argv, user_id=1111, session=None):
        monkeypatch.setattr("sys.argv", ["main.py", *argv])
        monkeypatch.setattr(auth, "validate_session", session or (lambda profile: user_id))
        code = 0
        try:
            runpy.run_module("main", run_name="__main__")
        except SystemExit as e:
            code = e.code
        return code, capsys.readouterr().out
    return _run


@pytest.mark.simple
def test_no_session_asks_to_login(run_cli, mocker):
    lists = mocker.patch.object(MediaFactory, "lists")

    code, out = run_cli("get-all-media", user_id=None)

    assert (code, "PLEASE LOGIN FIRST" in out, lists.called) == (0, True, False)


@pytest.mark.simple
def test_logout_uses_given_profile(run_cli, mocker):
    logout = mocker.patch.object(auth, "logout")

    run_cli("--profile", "arpit", "logout")

    logout.assert_called_once_with("arpit")


@pytest.mark.advanced
def test_protected_command_is_dispatched(run_cli, mocker):
    lists = mocker.patch.object(MediaFactory, "lists")

    assert run_cli("get-all-media")[0] == 0
    lists.assert_called_once()


@pytest.mark.advanced
def test_add_review_uses_session_user_id(run_cli, mocker):
    add = mocker.patch.object(reviewFactory, "addReview")

    run_cli("add-review", "--mid", "12", "--rating", "5", "--comment", "great", user_id=1113)

    add.assert_called_once_with(1113, 12, 5, "great")


@pytest.mark.advanced
def test_value_error_prints_message_and_exits_1(run_cli, mocker):
    mocker.patch.object(MediaFactory, "addfavorite", side_effect=ValueError("MEDIA ID DOES NOT EXIST: 9"))

    assert run_cli("addfavorite", "--mid", "9") == (1, "ERROR: MEDIA ID DOES NOT EXIST: 9\n")


@pytest.mark.advanced
def test_missing_file_prints_message_and_exits_1(run_cli, tmp_path):
    code, out = run_cli("bulk-reviews", "--file", str(tmp_path / "nope.csv"))

    assert (code, "ERROR: FILE NOT FOUND" in out) == (1, True)


@pytest.mark.advanced
def test_recommend_top_zero_is_rejected(run_cli):
    assert run_cli("recommend", "--top", "0") == (1, "ERROR: --top must be a positive integer\n")


@pytest.mark.advanced
def test_database_error_prints_short_message(run_cli, mocker):
    mocker.patch.object(MediaFactory, "lists", side_effect=psycopg.OperationalError("server closed"))

    code, out = run_cli("get-all-media")

    assert (code, out.startswith("DATABASE ERROR:")) == (1, True)


@pytest.mark.advanced
def test_redis_down_prints_message(run_cli):
    def down(profile):
        raise redis.ConnectionError("refused")

    assert run_cli("favorite", session=down) == (1, "ERROR: CANNOT CONNECT TO REDIS. IS IT RUNNING?\n")


@pytest.mark.advanced
def test_unexpected_error_points_to_log(run_cli, mocker):
    mocker.patch.object(MediaFactory, "lists", side_effect=RuntimeError("boom"))

    assert run_cli("get-all-media") == (1, "UNEXPECTED ERROR. SEE LOGS.log FOR DETAILS\n")


@pytest.mark.advanced
def test_ctrl_c_exits_130(run_cli, mocker):
    mocker.patch.object(MediaFactory, "lists", side_effect=KeyboardInterrupt)

    assert run_cli("get-all-media")[0] == 130


@pytest.mark.advanced
def test_bulk_media_opens_and_closes_async_pool(run_cli, monkeypatch, write_file):
    pool = FakeAsyncPool()
    monkeypatch.setattr(db_module, "pool", pool)
    monkeypatch.setattr(mediaFactory, "pool", pool)

    code, out = run_cli("bulk-media", "--file", str(write_file("m.csv", "a,movie,drama\n")))

    assert (code, pool.opened, pool.closed, "1 OK" in out) == (0, 1, 1, True)
