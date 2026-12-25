"""Review service: reviewFactory (add / bulk / fetch) and redis_cache invalidation."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest
import redis.exceptions

import redis_cache
import reviewFactory as review_module
from reviewFactory import reviewFactory

pytestmark = pytest.mark.unit


@pytest.fixture
def fake_redis(monkeypatch):
    client = MagicMock(name="redis_client")
    client.get = AsyncMock(return_value=None)
    client.set = AsyncMock()
    monkeypatch.setattr(review_module, "redis_client", client)
    return client


@pytest.fixture
def invalidate(monkeypatch):
    mock = AsyncMock()
    monkeypatch.setattr(review_module, "invalidate_reviews_cache", mock)
    return mock


class TestAddReview:
    def test_add_review_invalidates_cache_for_media_name(self, use_fake_pool, monkeypatch, invalidate):
        use_fake_pool(review_module)
        monkeypatch.setattr(review_module, "insert_review", AsyncMock(return_value="suits"))

        asyncio.run(reviewFactory.addReview(1, 11214, 5, "great"))

        invalidate.assert_awaited_once_with("suits")

    def test_add_review_passes_values_to_repository(self, use_fake_pool, fake_conn, monkeypatch, invalidate):
        use_fake_pool(review_module)
        insert = AsyncMock(return_value="suits")
        monkeypatch.setattr(review_module, "insert_review", insert)

        asyncio.run(reviewFactory.addReview(1, 11214, 5, "great"))

        insert.assert_awaited_once_with(fake_conn, 1, 11214, 5, "great")

    def test_add_review_unknown_media_does_not_invalidate_cache(self, use_fake_pool, monkeypatch, invalidate):
        use_fake_pool(review_module)
        monkeypatch.setattr(review_module, "insert_review", AsyncMock(side_effect=ValueError("MEDIA ID DOES NOT EXIST")))

        with pytest.raises(ValueError, match="MEDIA ID DOES NOT EXIST"):
            asyncio.run(reviewFactory.addReview(1, 99999, 5, "x"))

        invalidate.assert_not_awaited()


class TestBulkReview:
    def test_bulk_review_no_valid_reviews_prints_message(self, monkeypatch, invalidate, capsys):
        monkeypatch.setattr(review_module, "submit_reviews_threaded", lambda *a: (0, set()))

        asyncio.run(reviewFactory.bulk_review("f.csv", user_id=1))

        assert capsys.readouterr().out == "No valid reviews found in CSV\n"
        invalidate.assert_not_awaited()

    def test_bulk_review_invalidates_each_affected_media(self, monkeypatch, invalidate):
        monkeypatch.setattr(review_module, "submit_reviews_threaded", lambda *a: (3, {"suits", "skyfall"}))

        asyncio.run(reviewFactory.bulk_review("f.csv", user_id=1))

        assert sorted(c.args[0] for c in invalidate.await_args_list) == ["skyfall", "suits"]

    def test_bulk_review_forwards_file_user_and_workers(self, monkeypatch, invalidate):
        submit = MagicMock(return_value=(1, {"a"}))
        monkeypatch.setattr(review_module, "submit_reviews_threaded", submit)

        asyncio.run(reviewFactory.bulk_review("f.csv", user_id=9, workers=2))

        submit.assert_called_once_with("f.csv", 9, 2)

    def test_bulk_review_prints_summary(self, monkeypatch, invalidate, capsys):
        monkeypatch.setattr(review_module, "submit_reviews_threaded", lambda *a: (150, {"a"}))

        asyncio.run(reviewFactory.bulk_review("f.csv", user_id=9, workers=4))

        assert capsys.readouterr().out == "Successfully processed 150 reviews for user 9 using 4 workers\n"


class TestFetchReviews:
    def test_fetch_reviews_negative_k_raises_value_error(self):
        with pytest.raises(ValueError, match="k must be non-negative"):
            asyncio.run(reviewFactory.fetch_reviews("suits", -1))

    def test_fetch_reviews_cache_hit_prints_cached_rows_without_db(self, fake_redis, use_fake_pool, fake_conn, capsys):
        use_fake_pool(review_module)
        fake_redis.get.return_value = json.dumps([["suits", 5, "Sharp"]])

        asyncio.run(reviewFactory.fetch_reviews("suits", 2))

        assert capsys.readouterr().out.splitlines() == [
            "CACHE HIT: Fetching from Redis",
            "NAME: suits | Rating: 5 | Comment: Sharp",
        ]
        fake_conn.execute.assert_not_awaited()

    def test_fetch_reviews_cache_key_includes_lowercased_name_and_k(self, fake_redis, use_fake_pool):
        use_fake_pool(review_module)

        asyncio.run(reviewFactory.fetch_reviews("Suits", 3))

        fake_redis.get.assert_awaited_once_with("reviews:suits:3")

    def test_fetch_reviews_cache_miss_queries_db_with_name_and_limit(self, fake_redis, use_fake_pool, fake_conn):
        use_fake_pool(review_module)

        asyncio.run(reviewFactory.fetch_reviews("suits", 3))

        assert fake_conn.execute.await_args.args[1] == ("suits", 3)

    def test_fetch_reviews_cache_miss_stores_rows_with_ttl(self, fake_redis, use_fake_pool, fake_conn, make_cursor):
        use_fake_pool(review_module)
        fake_conn.execute.return_value = make_cursor([("suits", 4, "Good")])

        asyncio.run(reviewFactory.fetch_reviews("suits", None))

        fake_redis.set.assert_awaited_once_with(
            "reviews:suits:None", json.dumps([["suits", 4, "Good"]]), ex=review_module.CACHE_TTL
        )

    def test_fetch_reviews_redis_read_error_falls_back_to_db(
        self, fake_redis, use_fake_pool, fake_conn, make_cursor, capsys
    ):
        use_fake_pool(review_module)
        fake_redis.get.side_effect = redis.exceptions.ConnectionError("down")
        fake_conn.execute.return_value = make_cursor([("suits", 4, "Good")])

        asyncio.run(reviewFactory.fetch_reviews("suits"))

        assert capsys.readouterr().out.splitlines()[-1] == "NAME: suits | Rating: 4 | Comment: Good"

    def test_fetch_reviews_redis_write_error_still_prints_rows(
        self, fake_redis, use_fake_pool, fake_conn, make_cursor, capsys
    ):
        use_fake_pool(review_module)
        fake_redis.set.side_effect = redis.exceptions.ConnectionError("down")
        fake_conn.execute.return_value = make_cursor([("suits", 4, "Good")])

        asyncio.run(reviewFactory.fetch_reviews("suits"))

        assert capsys.readouterr().out.splitlines()[-1] == "NAME: suits | Rating: 4 | Comment: Good"

    def test_fetch_reviews_no_rows_prints_not_found(self, fake_redis, use_fake_pool, capsys):
        use_fake_pool(review_module)

        asyncio.run(reviewFactory.fetch_reviews("ghost"))

        assert capsys.readouterr().out.splitlines()[-1] == "No reviews found for ghost"

    @pytest.mark.xfail(
        reason="BUG: the cache key lowercases the media name but the SQL query does not, "
        "so 'Suits' misses the DB row 'suits' and caches an empty result under 'suits'",
    )
    def test_fetch_reviews_mixed_case_name_queries_lowercased_name(self, fake_redis, use_fake_pool, fake_conn):
        use_fake_pool(review_module)

        asyncio.run(reviewFactory.fetch_reviews("Suits", 3))

        assert fake_conn.execute.await_args.args[1] == ("suits", 3)


class TestInvalidateReviewsCache:
    @pytest.fixture
    def cache_client(self, monkeypatch):
        client = MagicMock(name="redis_client")
        client.delete = AsyncMock()
        monkeypatch.setattr(redis_cache, "redis_client", client)
        return client

    @staticmethod
    def scan_returning(keys):
        async def _scan(match):
            for key in keys:
                yield key

        return MagicMock(side_effect=_scan)

    def test_invalidate_reviews_cache_deletes_all_matching_keys(self, cache_client):
        cache_client.scan_iter = self.scan_returning(["reviews:suits:None", "reviews:suits:3"])

        asyncio.run(redis_cache.invalidate_reviews_cache("Suits"))

        cache_client.delete.assert_awaited_once_with("reviews:suits:None", "reviews:suits:3")

    def test_invalidate_reviews_cache_scans_lowercased_pattern(self, cache_client):
        cache_client.scan_iter = self.scan_returning([])

        asyncio.run(redis_cache.invalidate_reviews_cache("Suits"))

        cache_client.scan_iter.assert_called_once_with(match="reviews:suits:*")

    def test_invalidate_reviews_cache_no_keys_skips_delete(self, cache_client):
        cache_client.scan_iter = self.scan_returning([])

        asyncio.run(redis_cache.invalidate_reviews_cache("suits"))

        cache_client.delete.assert_not_awaited()

    def test_invalidate_reviews_cache_redis_error_is_swallowed(self, cache_client, caplog):
        cache_client.scan_iter = self.scan_returning(["k"])
        cache_client.delete.side_effect = redis.exceptions.ConnectionError("down")

        asyncio.run(redis_cache.invalidate_reviews_cache("suits"))

        assert "CACHE INVALIDATION FAILED" in caplog.text
