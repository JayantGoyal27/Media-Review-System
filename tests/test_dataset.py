"""Dataset-level checks on src/reviews_3.csv (opened read-only)."""

import csv
from collections import defaultdict
from statistics import mean

import pytest

from threading_reviews import read_reviews

pytestmark = pytest.mark.integration

EXPECTED_REVIEW_COUNT = 150


@pytest.fixture
def dataset_reviews(dataset_reviews_path):
    return read_reviews(dataset_reviews_path, userid=1)


@pytest.fixture
def ratings_by_media(dataset_reviews):
    grouped = defaultdict(list)
    for _, media_id, rating, _ in dataset_reviews:
        grouped[media_id].append(rating)
    return grouped


def test_dataset_raw_file_has_expected_review_count(dataset_reviews_path):
    with open(dataset_reviews_path, encoding="utf-8", newline="") as f:
        rows = [row for row in csv.reader(f) if row]

    assert len(rows) == EXPECTED_REVIEW_COUNT


def test_dataset_parser_accepts_every_review(dataset_reviews):
    assert len(dataset_reviews) == EXPECTED_REVIEW_COUNT


def test_dataset_every_review_has_non_empty_comment(dataset_reviews):
    assert [r for r in dataset_reviews if not r[3].strip()] == []


@pytest.mark.parametrize(
    ("media_id", "expected_ratings", "expected_average"),
    [(11214, [4, 5, 3, 4], "4.00"), (11253, [5, 4], "4.50")],
)
def test_dataset_known_media_average_matches_expected(ratings_by_media, media_id, expected_ratings, expected_average):
    ratings = ratings_by_media[media_id]

    assert (sorted(ratings), f"{mean(ratings):.2f}") == (sorted(expected_ratings), expected_average)
