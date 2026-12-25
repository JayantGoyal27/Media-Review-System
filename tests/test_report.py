"""Report formatting and average-rating display: mediaFactory.fetchmedia / lists.

Averages are computed by PostgreSQL views (movies / songs / webshows) and
returned as NUMERIC (Decimal); these tests mock those rows and verify how
Python renders them.
"""

import asyncio
import re
from decimal import Decimal
from unittest.mock import AsyncMock, call

import pytest

import mediaFactory
from mediaFactory import MediaFactory, fetchmedia

pytestmark = pytest.mark.unit

REPORT_LINE = re.compile(r"^ID: (\d+) \| Name: (.+?) \| Rating: (\S+) \| Genre: (\S+)$")


@pytest.fixture
def render(use_fake_pool, fake_conn, make_cursor, capsys):
    """Run fetchmedia over the given rows and return the report lines (header excluded)."""
    use_fake_pool(mediaFactory)

    def _render(rows, media_type="songs"):
        fake_conn.execute.return_value = make_cursor(rows)
        asyncio.run(fetchmedia(media_type))
        return capsys.readouterr().out.splitlines()[1:]

    return _render


def rating_of(line):
    return REPORT_LINE.match(line).group(3)


class TestRatingFormatting:
    @pytest.mark.parametrize(
        ("db_rating", "expected"),
        [
            (Decimal("4.5"), "4.50"),
            (Decimal("4"), "4.00"),
            (4, "4.00"),
            (4.5, "4.50"),
            (Decimal("4.3333333333"), "4.33"),
            (Decimal("3.6666666667"), "3.67"),
            (Decimal("0"), "0.00"),
            (Decimal("5.00"), "5.00"),
        ],
    )
    def test_fetchmedia_rating_is_rendered_with_two_decimals(self, render, db_rating, expected):
        [line] = render([(11214, "life is real", db_rating, "pop")])

        assert rating_of(line) == expected

    @pytest.mark.parametrize(
        ("media_id", "name", "db_rating", "expected"),
        [
            (11214, "life is real", Decimal("4.0000000000000000"), "4.00"),  # 4,5,3,4
            (11253, "media 11253", Decimal("4.5000000000000000"), "4.50"),  # 5,4
        ],
    )
    def test_fetchmedia_known_dataset_average_is_rendered(self, render, media_id, name, db_rating, expected):
        [line] = render([(media_id, name, db_rating, "pop")])

        assert rating_of(line) == expected

    def test_fetchmedia_media_without_reviews_renders_none(self, render):
        [line] = render([(11299, "unreviewed", None, "drama")])

        assert rating_of(line) == "None"


class TestReportLayout:
    @pytest.mark.parametrize(
        "name",
        [
            pytest.param("x", marks=pytest.mark.xfail(reason="BUG: name is padded with {name:<20}")),
            pytest.param("life is real", marks=pytest.mark.xfail(reason="BUG: name is padded with {name:<20}")),
            "exactly twenty chars",
            "a much longer media name than twenty characters",
        ],
    )
    def test_fetchmedia_line_matches_exact_report_format(self, render, name):
        [line] = render([(11214, name, Decimal("4.00"), "pop")])

        assert line == f"ID: 11214 | Name: {name} | Rating: 4.00 | Genre: pop"

    @pytest.mark.xfail(reason="BUG: name is padded with {name:<20}, adding spaces before the delimiter")
    def test_fetchmedia_spec_example_line_is_exact(self, render):
        [line] = render([(11214, "life is real", Decimal("4"), "pop")])

        assert line == "ID: 11214 | Name: life is real | Rating: 4.00 | Genre: pop"

    @pytest.mark.parametrize("rating", [Decimal("4.5"), None])
    def test_fetchmedia_line_has_four_labelled_fields(self, render, rating):
        [line] = render([(11214, "life is real", rating, "pop")])

        assert [part.split(":")[0].strip() for part in line.split(" | ")] == ["ID", "Name", "Rating", "Genre"]

    @pytest.mark.parametrize("rating", [Decimal("4.5"), None])
    def test_fetchmedia_line_has_no_trailing_whitespace(self, render, rating):
        [line] = render([(11214, "life is real", rating, "pop")])

        assert line == line.rstrip()

    def test_fetchmedia_long_name_is_not_truncated(self, render):
        name = "a" * 45

        [line] = render([(1, name, Decimal("3"), "rock")])

        assert REPORT_LINE.match(line).group(2) == name

    def test_fetchmedia_prints_uppercase_header_first(self, use_fake_pool, fake_conn, make_cursor, capsys):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([(1, "a", Decimal("3"), "rock")])

        asyncio.run(fetchmedia("movies"))

        assert capsys.readouterr().out.splitlines()[0] == "MOVIES:"

    def test_fetchmedia_preserves_database_row_order(self, render):
        rows = [(3, "c", Decimal("1"), "pop"), (1, "a", Decimal("5"), "pop"), (2, "b", Decimal("3"), "pop")]

        lines = render(rows)

        assert [REPORT_LINE.match(line).group(1) for line in lines] == ["3", "1", "2"]

    def test_fetchmedia_queries_view_named_after_type(self, use_fake_pool, fake_conn, make_cursor):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([(1, "a", Decimal("3"), "rock")])

        asyncio.run(fetchmedia("webshows"))

        [interpolation] = fake_conn.execute.await_args.args[0].interpolations
        assert (interpolation.value, interpolation.format_spec) == ("webshows", "i")

    @pytest.mark.xfail(
        reason="BUG: fetchmedia logs the loop variable 'genre' after the loop, raising "
        "UnboundLocalError when a view has no rows",
        raises=UnboundLocalError,
    )
    def test_fetchmedia_empty_view_prints_only_header(self, render):
        assert render([]) == []


class TestListCommands:
    def test_lists_fetches_every_media_view_in_order(self, mocker):
        fetch = mocker.patch.object(mediaFactory, "fetchmedia", new=AsyncMock())

        asyncio.run(MediaFactory.lists())

        assert fetch.await_args_list == [call("movies"), call("songs"), call("webshows")]

    def test_medialist_fetches_requested_view(self, mocker):
        fetch = mocker.patch.object(mediaFactory, "fetchmedia", new=AsyncMock())

        asyncio.run(MediaFactory.medialist("songs"))

        fetch.assert_awaited_once_with("songs")
