"""Media listing output: mediaFactory.fetchmedia / lists / medialist."""

import re
from decimal import Decimal

import pytest

import src.mediafactory.mediaFactory as mediaFactory
from src.mediafactory.mediaFactory import MediaFactory, fetchmedia

pytestmark = pytest.mark.unit

LINE = re.compile(r"^ID: (\d+) \| Name: (.+?)\s* \| Rating: (\S+) \| Genre: (\S+)$")


@pytest.fixture
def render(db, capsys):
    def _render(rows, media_type="songs"):
        db.responses = [rows]
        fetchmedia(media_type)
        return capsys.readouterr().out.splitlines()

    return _render


@pytest.mark.simple
class TestHeaderAndRows:
    def test_header_is_uppercase_type(self, render):
        assert render([], "movies")[0] == "MOVIES:"

    def test_empty_view_prints_only_header(self, render):
        assert render([]) == ["SONGS:"]

    def test_one_row_prints_one_line(self, render):
        assert len(render([(1, "a", Decimal("3"), "rock")])) == 2

    def test_line_contains_all_fields(self, render):
        line = render([(11214, "life is real", Decimal("4"), "pop")])[1]

        assert LINE.match(line).groups() == ("11214", "life is real", "4.00", "pop")


@pytest.mark.intermediate
class TestRatingFormat:
    @pytest.mark.parametrize(
        ("db_rating", "expected"),
        [
            (Decimal("4.5"), "4.50"),
            (Decimal("4"), "4.00"),
            (Decimal("4.3333333333"), "4.33"),
            (Decimal("3.6666666667"), "3.67"),
            (Decimal("0"), "0.00"),
            (5, "5.00"),
        ],
    )
    def test_rating_has_two_decimals(self, render, db_rating, expected):
        line = render([(1, "x", db_rating, "pop")])[1]

        assert LINE.match(line).group(3) == expected

    def test_unrated_media_shows_none(self, render):
        line = render([(1, "x", None, "pop")])[1]

        assert LINE.match(line).group(3) == "None"

    def test_long_name_is_not_truncated(self, render):
        name = "a" * 45

        assert LINE.match(render([(1, name, Decimal("3"), "rock")])[1]).group(2) == name

    def test_rows_keep_database_order(self, render):
        rows = [(3, "c", Decimal("1"), "pop"), (1, "a", Decimal("5"), "pop"), (2, "b", Decimal("3"), "pop")]

        assert [LINE.match(line).group(1) for line in render(rows)[1:]] == ["3", "1", "2"]


@pytest.mark.intermediate
class TestQueries:
    def test_view_name_is_passed_as_identifier(self, db):
        fetchmedia("webshows")

        [interp] = db.calls[0][0].interpolations
        assert (interp.value, interp.format_spec) == ("webshows", "i")

    def test_filter_by_ids_adds_id_list(self, db):
        fetchmedia("movies", [1, 2])

        values = [i.value for i in db.calls[0][0].interpolations]
        assert values == ["movies", [1, 2]]

    def test_lists_fetches_all_views_in_order(self, mocker):
        fetch = mocker.patch.object(mediaFactory, "fetchmedia")

        MediaFactory.lists()

        assert [c.args for c in fetch.call_args_list] == [("movies",), ("songs",), ("webshows",)]

    def test_medialist_fetches_requested_view(self, mocker):
        fetch = mocker.patch.object(mediaFactory, "fetchmedia")

        MediaFactory.medialist("songs")

        fetch.assert_called_once_with("songs")
