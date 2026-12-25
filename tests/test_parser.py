"""Review parsing: threading_reviews.read_reviews (CSV line -> review tuple)."""

import logging

import pytest

from threading_reviews import read_reviews

USER_ID = 7

pytestmark = pytest.mark.unit


def parse(write_file, content):
    return read_reviews(write_file("reviews.csv", content), USER_ID)


class TestValidLines:
    @pytest.mark.parametrize(
        ("line", "expected"),
        [
            ('11213,5,"Excellent action sequences"', (11213, 5, "Excellent action sequences")),
            ("11213,3,unquoted comment", (11213, 3, "unquoted comment")),
            ('11213,4,""', (11213, 4, "")),
            ('11214,1,"Lowest real score"', (11214, 1, "Lowest real score")),
        ],
    )
    def test_read_reviews_valid_line_returns_review_tuple(self, write_file, line, expected):
        reviews = parse(write_file, line + "\n")

        assert reviews == [(USER_ID, *expected)]

    def test_read_reviews_valid_line_converts_ids_and_ratings_to_int(self, write_file):
        [(_, media_id, rating, _)] = parse(write_file, '11213,5,"x"\n')

        assert (type(media_id), type(rating)) == (int, int)

    def test_read_reviews_multiple_lines_preserve_file_order(self, write_file):
        reviews = parse(write_file, '3,1,"c"\n1,2,"a"\n2,3,"b"\n')

        assert [r[1] for r in reviews] == [3, 1, 2]

    def test_read_reviews_last_line_without_newline_is_parsed(self, write_file):
        reviews = parse(write_file, '11213,5,"a"\n11214,4,"b"')

        assert [r[1] for r in reviews] == [11213, 11214]


class TestCommentQuoting:
    @pytest.mark.parametrize(
        ("line", "expected_comment"),
        [
            ('11213,4,"Fast, loud, and fun"', "Fast, loud, and fun"),
            ('11213,4,"He said ""wow"" twice"', 'He said "wow" twice'),
            ('11213,4,"""Quoted"", with comma"', '"Quoted", with comma'),
            ('11213,4,"line one\nline two"', "line one\nline two"),
        ],
    )
    def test_read_reviews_quoted_comment_is_unescaped(self, write_file, line, expected_comment):
        [(_, _, _, comment)] = parse(write_file, line + "\n")

        assert comment == expected_comment


class TestMalformedLines:
    def test_read_reviews_blank_lines_are_skipped(self, write_file):
        reviews = parse(write_file, '\n11213,5,"a"\n\n\n11214,4,"b"\n\n')

        assert len(reviews) == 2

    @pytest.mark.parametrize(
        "line",
        [
            "11213,5",
            "11213",
            '11213,5,"a",extra',
            '1111,11213,5,"four-column format with user id"',
        ],
        ids=["two-fields", "one-field", "four-fields", "legacy-uid-format"],
    )
    def test_read_reviews_wrong_field_count_is_skipped(self, write_file, line):
        assert parse(write_file, line + "\n") == []

    @pytest.mark.parametrize(
        "line",
        ['11213,five,"x"', 'abc,5,"x"', '11213,,"x"', ',5,"x"'],
        ids=["word-rating", "word-id", "empty-rating", "empty-id"],
    )
    def test_read_reviews_non_numeric_field_is_skipped(self, write_file, line):
        assert parse(write_file, line + "\n") == []

    def test_read_reviews_invalid_line_does_not_drop_valid_neighbours(self, write_file):
        reviews = parse(write_file, '11213,5,"a"\n11213,bad,"b"\n11214,4,"c"\n')

        assert [r[1] for r in reviews] == [11213, 11214]

    def test_read_reviews_invalid_row_logs_warning_with_row_number(self, write_file, caplog):
        with caplog.at_level(logging.WARNING, logger="media_review"):
            parse(write_file, '11213,5,"a"\n11213,bad,"b"\n')

        assert "INVALID CSV ROW 2" in caplog.text

    def test_read_reviews_wrong_field_count_logs_error_with_row_number(self, write_file, caplog):
        with caplog.at_level(logging.ERROR, logger="media_review"):
            parse(write_file, "11213,5\n")

        assert "INVALID CSV FORMAT AT ROW 1" in caplog.text


class TestWhitespace:
    def test_read_reviews_spaces_around_numbers_are_tolerated(self, write_file):
        [(_, media_id, rating, comment)] = parse(write_file, ' 11213 , 5 ,"Nice"\n')

        assert (media_id, rating, comment) == (11213, 5, "Nice")

    def test_read_reviews_unquoted_comment_whitespace_is_preserved(self, write_file):
        [(_, _, _, comment)] = parse(write_file, "11213,5,  padded  \n")

        assert comment == "  padded  "

    @pytest.mark.xfail(
        reason="BUG: csv.reader is used without skipinitialspace=True, so a space "
        'before the opening quote keeps the literal quotes: \' "Great"\'',
    )
    def test_read_reviews_space_before_quoted_comment_strips_quotes(self, write_file):
        [(_, _, _, comment)] = parse(write_file, '11213, 5, "Great"\n')

        assert comment == "Great"


class TestRatingRange:
    @pytest.mark.parametrize("rating", [0, 1, 2, 3, 4, 5])
    def test_read_reviews_rating_in_range_is_accepted(self, write_file, rating):
        [(_, _, parsed, _)] = parse(write_file, f'11213,{rating},"x"\n')

        assert parsed == rating

    @pytest.mark.parametrize(
        "rating",
        ["6", "-1", "-5", "10", "4.5", "0.0", "1e1"],
        ids=["six", "minus-one", "minus-five", "ten", "decimal", "zero-decimal", "exponent"],
    )
    def test_read_reviews_rating_out_of_range_or_decimal_is_skipped(self, write_file, rating):
        assert parse(write_file, f'11213,{rating},"x"\n') == []
