"""CLI argument parsing (cli.py) and command dispatch (main.py)."""

import asyncio
import sys
from argparse import Namespace
from unittest.mock import AsyncMock

import pytest

import main
from cli import create_parser, parse_args


def parse(*argv):
    return create_parser().parse_args(list(argv))


@pytest.mark.unit
class TestParser:
    def test_parser_no_command_exits(self):
        with pytest.raises(SystemExit):
            parse()

    def test_parser_unknown_command_exits(self):
        with pytest.raises(SystemExit):
            parse("delete-everything")

    @pytest.mark.parametrize("rating", ["0", "5"])
    def test_add_review_parser_boundary_rating_is_accepted(self, rating):
        assert parse("add-review", "--mid", "11214", "--rating", rating).rating == int(rating)

    @pytest.mark.parametrize("rating", ["6", "-1", "4.5", "five"])
    def test_add_review_parser_invalid_rating_exits(self, rating):
        with pytest.raises(SystemExit):
            parse("add-review", "--mid", "11214", "--rating", rating)

    def test_add_review_parser_non_numeric_media_id_exits(self):
        with pytest.raises(SystemExit):
            parse("add-review", "--mid", "abc", "--rating", "4")

    def test_add_review_parser_comment_defaults_to_empty(self):
        assert parse("add-review", "--mid", "1", "--rating", "4").comment == ""

    @pytest.mark.parametrize("media_type", ["movies", "songs", "webshows"])
    def test_list_media_parser_valid_view_is_accepted(self, media_type):
        assert parse("list-media", "--type", media_type).type == media_type

    def test_list_media_parser_singular_type_exits(self):
        with pytest.raises(SystemExit):
            parse("list-media", "--type", "movie")

    def test_list_reviews_parser_k_defaults_to_none(self):
        assert parse("list-reviews", "--name", "suits").k is None

    def test_bulk_reviews_parser_workers_defaults_to_four(self):
        assert parse("bulk-reviews", "--file", "r.csv").workers == 4

    def test_recommend_parser_top_defaults_to_ten(self):
        assert parse("recommend", "--user", "1").top == 10

    def test_parse_args_reads_sys_argv(self, monkeypatch):
        monkeypatch.setattr(sys, "argv", ["main.py", "bulk-media", "--file", "media.txt"])

        assert parse_args() == Namespace(command="bulk-media", file="media.txt")


@pytest.fixture
def app(monkeypatch, fake_pool):
    """Patch main's collaborators; returns a namespace of mocks."""
    mocks = Namespace(
        pool=fake_pool,
        login=AsyncMock(),
        logout=AsyncMock(),
        validate_session=AsyncMock(return_value=7),
        media=AsyncMock(),
        reviews=AsyncMock(),
        recommend=AsyncMock(),
    )
    monkeypatch.setattr(main, "pool", fake_pool)
    monkeypatch.setattr(main, "login", mocks.login)
    monkeypatch.setattr(main, "logout", mocks.logout)
    monkeypatch.setattr(main, "validate_session", mocks.validate_session)
    monkeypatch.setattr(main, "show_recommendations", mocks.recommend)
    for name in ("createMedia", "bulkMediaCreation", "medialist", "lists"):
        monkeypatch.setattr(main.MediaFactory, name, getattr(mocks.media, name))
    for name in ("addReview", "bulk_review", "fetch_reviews"):
        monkeypatch.setattr(main.reviewFactory, name, getattr(mocks.reviews, name))

    def run(*argv):
        monkeypatch.setattr(main, "parse_args", lambda: create_parser().parse_args(list(argv)))
        asyncio.run(main.main())

    mocks.run = run
    return mocks


@pytest.mark.integration
class TestMainDispatch:
    def test_main_login_opens_pool_and_logs_in(self, app):
        app.run("login")

        app.login.assert_awaited_once()
        assert app.pool.opened == 1

    def test_main_logout_skips_session_check(self, app):
        app.run("logout")

        app.logout.assert_awaited_once()
        app.validate_session.assert_not_awaited()

    def test_main_invalid_session_blocks_protected_command(self, app, capsys):
        app.validate_session.return_value = None

        app.run("get-all-media")

        assert capsys.readouterr().out == "SESSION EXPIRED OR INVALID\nPLEASE LOGIN FIRST\n"
        app.media.lists.assert_not_awaited()
        assert app.pool.opened == 0

    @pytest.mark.parametrize(
        ("argv", "target", "expected_args", "expected_kwargs"),
        [
            (["add-media", "--type", "song", "--name", "x", "--genre", "pop"], "media.createMedia", ("x", "song", "pop"), {}),
            (["bulk-media", "--file", "m.txt"], "media.bulkMediaCreation", ("m.txt",), {}),
            (["list-media", "--type", "songs"], "media.medialist", ("songs",), {}),
            (["get-all-media"], "media.lists", (), {}),
            (["add-review", "--mid", "11214", "--rating", "4", "--comment", "ok"], "reviews.addReview", (7, 11214, 4, "ok"), {}),
            (["bulk-reviews", "--file", "r.csv", "--workers", "2"], "reviews.bulk_review", ("r.csv",), {"user_id": 7, "workers": 2}),
            (["list-reviews", "--name", "suits", "--k", "3"], "reviews.fetch_reviews", ("suits", 3), {}),
            (["recommend", "--user", "7", "--top", "5"], "recommend", (), {"userid": 7, "k": 5}),
        ],
        ids=lambda v: v[0] if isinstance(v, list) else None,
    )
    def test_main_protected_command_dispatches_to_handler(self, app, argv, target, expected_args, expected_kwargs):
        app.run(*argv)

        handler = app
        for part in target.split("."):
            handler = getattr(handler, part)
        handler.assert_awaited_once_with(*expected_args, **expected_kwargs)

    @pytest.mark.parametrize("top", ["0", "-3"])
    def test_main_recommend_non_positive_top_raises_value_error(self, app, top):
        with pytest.raises(ValueError, match="--top must be a positive integer"):
            app.run("recommend", "--user", "7", "--top", top)

        app.recommend.assert_not_awaited()

    def test_main_create_event_loop_returns_selector_loop(self):
        loop = main.create_event_loop()
        try:
            assert isinstance(loop, asyncio.SelectorEventLoop)
        finally:
            loop.close()
