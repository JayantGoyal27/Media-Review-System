"""Genre-based recommendations (recommendation.py)."""

import asyncio
from decimal import Decimal

import pytest

import recommendation

pytestmark = pytest.mark.unit


@pytest.fixture
def db(use_fake_pool, fake_conn):
    use_fake_pool(recommendation)
    return fake_conn


def test_recommend_by_genre_passes_user_twice_and_limit(db):
    asyncio.run(recommendation.recommend_by_genre(1113, 5))

    assert db.execute.await_args.args[1] == (1113, 1113, 5)


def test_show_recommendations_formats_each_row(db, make_cursor, capsys):
    db.execute.return_value = make_cursor([(11214, "life is real", "song", "pop", Decimal("4.00"), Decimal("4.5"))])

    asyncio.run(recommendation.show_recommendations(1113, 3))

    assert capsys.readouterr().out.splitlines()[-1] == (
        "ID: 11214 | Name: life is real | Type: song | Genre: pop | Rating: 4.00 | Genre Preference: 4.50"
    )


def test_show_recommendations_unrated_media_shows_not_rated(db, make_cursor, capsys):
    db.execute.return_value = make_cursor([(1, "new", "movie", "drama", None, Decimal("4"))])

    asyncio.run(recommendation.show_recommendations(1113))

    assert "Rating: Not rated |" in capsys.readouterr().out


def test_show_recommendations_no_rows_prints_message(db, capsys):
    asyncio.run(recommendation.show_recommendations(1113))

    assert capsys.readouterr().out == "No genre-based recommendations available.\n"
