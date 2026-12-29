"""Checks on the bundled dataset src/data/reviews_3.csv (opened read-only)."""

from collections import defaultdict
from statistics import mean

import pytest

from threading_reviews import read_reviews

pytestmark = [pytest.mark.integration, pytest.mark.simple]


def test_dataset_has_150_valid_reviews(dataset_reviews_path):
    assert len(read_reviews(dataset_reviews_path, 1)) == 150


def test_dataset_every_media_average_is_in_range(dataset_reviews_path):
    ratings = defaultdict(list)
    for _, media_id, rating, _ in read_reviews(dataset_reviews_path, 1):
        ratings[media_id].append(rating)

    assert all(0 <= mean(r) <= 5 for r in ratings.values())
