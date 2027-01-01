"""Notifications for favorite media: notification.py."""

import pytest

from src.services.notification import fetchNotification, get_notifications

pytestmark = pytest.mark.unit


@pytest.mark.simple
def test_no_notifications_message(db, capsys):
    fetchNotification(1, 12)

    assert "No notifications found" in capsys.readouterr().out


@pytest.mark.simple
def test_notification_is_printed(db, capsys):
    db.responses = [[(5, "inception", 4, "nice")]]

    fetchNotification(1, 12)

    out = capsys.readouterr().out
    assert ("Media: inception" in out, "Rating: 4/5" in out, "Comment: nice" in out) == (True, True, True)


@pytest.mark.intermediate
def test_query_filters_by_user_and_media(db):
    get_notifications(7, 12)

    assert db.calls[0][1] == (7, 12, 7)


@pytest.mark.intermediate
def test_shown_notifications_are_marked_read(db):
    db.responses = [[(5, "a", 4, "x"), (6, "a", 3, "y")]]

    fetchNotification(7, 12)

    _, params = db.cursors[0].executemany_calls[0]
    assert params == [(7, 5), (7, 6)]
