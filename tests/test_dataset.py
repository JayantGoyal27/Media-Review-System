"""Checks on the bundled sample data in src/data (opened read-only)."""

import csv
from collections import Counter, defaultdict
from statistics import mean

import pytest

from conftest import DATA_DIR
from src.reviewfactory.threading_reviews import read_reviews

pytestmark = [pytest.mark.integration, pytest.mark.simple]


def raw_rows(name):
    with open(DATA_DIR / name, encoding="utf-8", newline="") as f:
        return [row for row in csv.reader(f) if row]


@pytest.mark.parametrize(
    ("name", "expected"),
    [("reviews_1.csv", 10), ("reviews_2.csv", 22), ("reviews_3.csv", 150), ("reviews.txt", 21)],
)
def test_review_file_has_expected_valid_reviews(name, expected):
    assert len(raw_rows(name)) == expected
    assert len(read_reviews(DATA_DIR / name, 1)) == expected


@pytest.mark.parametrize("name", ["reviews_1.csv", "reviews_2.csv", "reviews_3.csv", "reviews.txt"])
def test_review_file_has_three_columns_and_no_bom(name):
    assert {len(row) for row in raw_rows(name)} == {3}
    assert not (DATA_DIR / name).read_bytes().startswith(b"\xef\xbb\xbf")


def test_media_file_rows_are_valid_and_unique():
    rows = raw_rows("media.txt")

    assert len(rows) == 62
    assert {len(r) for r in rows} == {3}
    assert {r[1] for r in rows} == {"movie", "song", "show"}
    assert max(Counter((r[0].lower(), r[1]) for r in rows).values()) == 1


def test_dataset_every_media_average_is_in_range():
    ratings = defaultdict(list)
    for _, media_id, rating, _ in read_reviews(DATA_DIR / "reviews_3.csv", 1):
        ratings[media_id].append(rating)

    assert all(0 <= mean(r) <= 5 for r in ratings.values())
