"""Genre-based recommendations: recommendation.py."""

from decimal import Decimal

import pytest

from src.services.recommendation import recommend_by_genre, show_recommendations

pytestmark = pytest.mark.unit


@pytest.mark.simple
def test_no_recommendations_message(db, capsys):
    show_recommendations(1, 5)

    assert "No recommendations available." in capsys.readouterr().out


@pytest.mark.intermediate
def test_query_receives_user_twice_and_limit(db):
    recommend_by_genre(9, 3)

    assert db.calls[0][1] == (9, 9, 3)


@pytest.mark.intermediate
def test_items_are_grouped_under_their_heading(db, capsys):
    db.responses = [[(1, "dune", "movie", "sci-fi", Decimal("4.5"), Decimal("4.0")), (2, "hit", "song", "pop", None, None)]]

    show_recommendations(1, 5)

    out = capsys.readouterr().out
    movies, rest = out.split("========== SONGS ==========")
    assert "Name: dune" in movies and "Name: hit" in rest


@pytest.mark.intermediate
def test_missing_values_show_placeholders(db, capsys):
    db.responses = [[(2, "hit", "song", "pop", None, None)]]

    show_recommendations(1, 5)

    assert "Rating: Not rated | Genre Preference: N/A" in capsys.readouterr().out
