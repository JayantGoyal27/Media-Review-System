"""Review CSV parsing: threading_reviews.read_reviews."""

import pytest

from src.reviewfactory.threading_reviews import read_reviews

pytestmark = pytest.mark.unit

USER_ID = 7


def parse(write_file, content, name="reviews.csv"):
    return read_reviews(write_file(name, content), USER_ID)


@pytest.mark.simple
class TestValidRows:
    def test_single_row_returns_review_tuple(self, write_file):
        assert parse(write_file, '11213,5,"Great"\n') == [(USER_ID, 11213, 5, "Great")]

    def test_unquoted_comment_is_accepted(self, write_file):
        assert parse(write_file, "11213,3,nice song\n")[0][3] == "nice song"

    def test_empty_comment_is_accepted(self, write_file):
        assert parse(write_file, '11213,4,""\n')[0][3] == ""

    def test_ids_and_ratings_are_converted_to_int(self, write_file):
        [(_, media_id, rating, _)] = parse(write_file, '11213,5,"x"\n')

        assert (type(media_id), type(rating)) == (int, int)

    def test_user_id_is_attached_to_every_row(self, write_file):
        reviews = parse(write_file, '1,1,"a"\n2,2,"b"\n')

        assert {r[0] for r in reviews} == {USER_ID}

    def test_empty_file_returns_empty_list(self, write_file):
        assert parse(write_file, "") == []

    def test_blank_lines_are_ignored(self, write_file):
        assert len(parse(write_file, '\n1,1,"a"\n\n2,2,"b"\n\n')) == 2


@pytest.mark.intermediate
class TestRowOrderAndFormat:
    def test_rows_keep_file_order(self, write_file):
        reviews = parse(write_file, '3,1,"c"\n1,2,"a"\n2,3,"b"\n')

        assert [r[1] for r in reviews] == [3, 1, 2]

    def test_last_line_without_newline_is_parsed(self, write_file):
        assert [r[1] for r in parse(write_file, '1,1,"a"\n2,2,"b"')] == [1, 2]

    def test_crlf_line_endings_are_parsed(self, write_file):
        assert [r[3] for r in parse(write_file, '1,5,"a"\r\n2,4,"b"\r\n')] == ["a", "b"]

    def test_comment_with_comma_inside_quotes_is_kept(self, write_file):
        assert parse(write_file, '1,5,"good, really good"\n')[0][3] == "good, really good"

    def test_comment_with_escaped_quote_is_kept(self, write_file):
        assert parse(write_file, '1,5,"the ""best"" one"\n')[0][3] == 'the "best" one'

    def test_utf8_comment_round_trips(self, write_file):
        comment = "Café — 東京 ✨ naïve"

        assert parse(write_file, f'1,5,"{comment}"\n')[0][3] == comment

    @pytest.mark.parametrize("rating", ["0", "5"])
    def test_boundary_ratings_are_accepted(self, write_file, rating):
        assert parse(write_file, f'1,{rating},"x"\n')[0][2] == int(rating)

    def test_duplicate_media_rows_are_all_kept(self, write_file):
        assert len(parse(write_file, '1,5,"a"\n1,3,"b"\n')) == 2


@pytest.mark.intermediate
class TestInvalidRows:
    @pytest.mark.parametrize(
        "line",
        [
            '1,6,"too high"',
            '1,-1,"too low"',
            'abc,4,"bad media id"',
            '1,four,"bad rating"',
            '1,4.5,"decimal rating"',
            '1,4',
            '1,4,"x",extra',
            ',,',
        ],
    )
    def test_invalid_row_is_skipped(self, write_file, line):
        assert parse(write_file, line + "\n") == []

    def test_invalid_row_does_not_stop_later_rows(self, write_file):
        reviews = parse(write_file, '1,9,"bad"\n2,4,"good"\nxx,1,"bad"\n3,5,"good"\n')

        assert [r[1] for r in reviews] == [2, 3]

    def test_invalid_rating_is_logged_with_row_number(self, write_file, logs):
        parse(write_file, '1,4,"ok"\n1,9,"bad"\n')

        assert "INVALID CSV ROW 2" in logs.text

    def test_wrong_column_count_is_logged(self, write_file, logs):
        parse(write_file, "1,4\n")

        assert "INVALID CSV FORMAT AT ROW 1" in logs.text

    def test_missing_file_raises_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            read_reviews(tmp_path / "missing.csv", USER_ID)


@pytest.mark.advanced
class TestLargeAndRealFiles:
    def test_large_file_parses_every_row(self, write_file):
        content = "".join(f'{i % 60},{i % 6},"Review {i}, auto"\n' for i in range(2000))

        assert len(parse(write_file, content)) == 2000

    def test_mixed_valid_and_invalid_rows_count(self, write_file):
        lines = [f'{i},{i % 8},"r{i}"' for i in range(80)]  # ratings 6 and 7 are invalid

        assert len(parse(write_file, "\n".join(lines))) == 60

    @pytest.mark.xfail(reason="Known limitation: a UTF-8 BOM (Excel export) breaks the first media id", strict=True)
    def test_utf8_bom_first_row_is_parsed(self, write_file):
        path = write_file("bom.csv", '11213,5,"a"\n', encoding="utf-8-sig")

        assert len(read_reviews(path, USER_ID)) == 1
