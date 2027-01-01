"""Reviews and caching: review_insertion.py, reviewFactory.py, redis_cache.py."""

import json

import pytest
import redis

import src.reviewfactory.reviewFactory as review_module
from conftest import review_responder
from src.db.redis_cache import invalidate_reviews_cache
from src.reviewfactory.review_insertion import insert_review
from src.reviewfactory.reviewFactory import reviewFactory

pytestmark = pytest.mark.unit


@pytest.mark.simple
class TestInsertReview:
    def test_new_review_is_inserted(self, db):
        db.responder = review_responder({12: "inception"})

        assert insert_review(db, 1, 12, 5, "great") == "inception"
        assert "INSERT INTO reviews" in db.sql(2)

    def test_existing_review_is_updated(self, db):
        db.responder = review_responder({12: "inception"}, existing_reviews={(1, 12)})

        insert_review(db, 1, 12, 3, "changed my mind")

        assert "UPDATE reviews" in db.sql(2)

    def test_unknown_media_raises(self, db):
        db.responder = review_responder({})

        with pytest.raises(ValueError, match="MEDIA ID DOES NOT EXIST: 99"):
            insert_review(db, 1, 99, 5, "x")

    @pytest.mark.parametrize("rating", [-1, 6])
    def test_out_of_range_rating_raises_before_any_query(self, db, rating):
        with pytest.raises(ValueError, match="between 0 and 5"):
            insert_review(db, 1, 12, rating, "x")

        assert db.calls == []


@pytest.mark.intermediate
class TestCache:
    def test_cache_hit_skips_database(self, db, fake_redis, capsys):
        fake_redis.set("reviews:inception:None", json.dumps([["inception", 5, "wow"]]))

        reviewFactory.fetch_reviews("Inception")

        assert db.calls == []
        assert "CACHE HIT" in capsys.readouterr().out

    def test_cache_miss_reads_database_and_caches(self, db, fake_redis, capsys):
        db.responses = [[("inception", 5, "wow")]]

        reviewFactory.fetch_reviews("Inception", 2)

        assert db.calls[0][1] == ("inception", 2)
        assert json.loads(fake_redis.data["reviews:inception:2"]) == [["inception", 5, "wow"]]
        assert "NAME: inception | Rating: 5 | Comment: wow" in capsys.readouterr().out

    def test_redis_down_falls_back_to_database(self, db, fake_redis, capsys):
        fake_redis.fail_with = redis.ConnectionError("down")
        db.responses = [[("inception", 5, "wow")]]

        reviewFactory.fetch_reviews("inception")

        assert "NAME: inception" in capsys.readouterr().out

    def test_negative_k_raises(self, db, fake_redis):
        with pytest.raises(ValueError, match="non-negative"):
            reviewFactory.fetch_reviews("x", -1)

    def test_invalidate_removes_only_that_media(self, fake_redis):
        for key in ("reviews:inception:None", "reviews:inception:3", "reviews:titanic:None"):
            fake_redis.set(key, "[]")

        invalidate_reviews_cache("Inception")

        assert list(fake_redis.data) == ["reviews:titanic:None"]

    def test_invalidate_with_redis_down_does_not_raise(self, fake_redis):
        fake_redis.fail_with = redis.ConnectionError("down")

        invalidate_reviews_cache("inception")


@pytest.mark.advanced
class TestReviewCommands:
    def test_add_review_invalidates_stale_cache(self, db, fake_redis):
        db.responder = review_responder({12: "inception"})
        fake_redis.set("reviews:inception:None", "[]")

        reviewFactory.addReview(1, 12, 5, "great")

        assert fake_redis.data == {}

    def test_bulk_review_invalidates_each_affected_media(self, fake_redis, monkeypatch, capsys):
        monkeypatch.setattr(review_module, "submit_reviews_threaded", lambda f, u, w: (3, {"a", "b"}))
        for key in ("reviews:a:None", "reviews:b:5", "reviews:c:None"):
            fake_redis.set(key, "[]")

        reviewFactory.bulk_review("r.csv", user_id=1, workers=2)

        assert list(fake_redis.data) == ["reviews:c:None"]
        assert "Successfully processed 3 reviews for user 1 using 2 workers" in capsys.readouterr().out
