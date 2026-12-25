"""Threaded bulk import: batching, worker pools, and end-to-end import with a fake DB."""

import asyncio

import pytest

import threading_reviews
from threading_reviews import create_batches, process_review_batch, submit_reviews_threaded


@pytest.fixture
def worker_pool(monkeypatch, fake_pool):
    monkeypatch.setattr(threading_reviews, "create_pool", lambda: fake_pool)
    return fake_pool


@pytest.mark.unit
class TestCreateBatches:
    @pytest.mark.parametrize(
        ("items", "workers", "expected"),
        [
            ([1, 2, 3, 4, 5], 2, [[1, 3, 5], [2, 4]]),
            ([1, 2, 3], 1, [[1, 2, 3]]),
            ([1, 2], 4, [[1], [2]]),
            ([], 3, []),
        ],
        ids=["round-robin", "single-worker", "more-workers-than-items", "empty"],
    )
    def test_create_batches_distributes_round_robin_without_empty_batches(self, items, workers, expected):
        assert create_batches(items, workers) == expected

    def test_create_batches_keeps_every_review_exactly_once(self):
        items = list(range(151))

        batches = create_batches(items, 4)

        assert sorted(x for batch in batches for x in batch) == items


@pytest.mark.unit
class TestProcessReviewBatch:
    def test_process_review_batch_returns_affected_media_names(self, worker_pool, fake_conn, make_cursor):
        fake_conn.execute.side_effect = lambda sql, params: make_cursor([(f"media {params[0]}",)])

        result = asyncio.run(process_review_batch([(1, 11214, 4, "a"), (1, 11214, 5, "b"), (1, 11253, 5, "c")]))

        assert result == {"media 11214", "media 11253"}

    def test_process_review_batch_unknown_media_raises_value_error(self, worker_pool, fake_conn, make_cursor):
        fake_conn.execute.return_value = make_cursor([])

        with pytest.raises(ValueError, match="MEDIA ID DOES NOT EXIST: 99999"):
            asyncio.run(process_review_batch([(1, 99999, 4, "a")]))


@pytest.mark.unit
class TestSubmitReviewsThreaded:
    @pytest.mark.parametrize("workers", [0, -1])
    def test_submit_reviews_threaded_non_positive_workers_raises_value_error(self, known_reviews_csv, workers):
        with pytest.raises(ValueError, match="workers must be at least 1"):
            submit_reviews_threaded(known_reviews_csv, 1, workers)

    def test_submit_reviews_threaded_returns_count_and_union_of_media(self, known_reviews_csv, monkeypatch):
        monkeypatch.setattr(threading_reviews, "worker", lambda batch: {f"m{r[1]}" for r in batch})

        result = submit_reviews_threaded(known_reviews_csv, 1, workers=3)

        assert result == (6, {"m11214", "m11253"})

    def test_submit_reviews_threaded_sends_every_review_to_workers(self, known_reviews_csv, monkeypatch):
        seen = []
        monkeypatch.setattr(threading_reviews, "worker", lambda batch: seen.extend(batch) or set())

        submit_reviews_threaded(known_reviews_csv, 42, workers=4)

        assert sorted((r[0], r[1], r[2]) for r in seen) == sorted(
            [(42, 11214, 4), (42, 11214, 5), (42, 11214, 3), (42, 11214, 4), (42, 11253, 5), (42, 11253, 4)]
        )


@pytest.mark.integration
class TestThreadedImportEndToEnd:
    def test_submit_reviews_threaded_inserts_every_review_through_real_workers(
        self, known_reviews_csv, worker_pool, fake_conn, make_cursor
    ):
        fake_conn.execute.side_effect = lambda sql, params: make_cursor([(f"media {params[0]}",)])

        count, media = submit_reviews_threaded(known_reviews_csv, 1, workers=2)

        inserts = [c.args[1] for c in fake_conn.execute.call_args_list if "INSERT" in c.args[0]]
        assert (count, media, len(inserts)) == (6, {"media 11214", "media 11253"}, 6)

    def test_submit_reviews_threaded_unknown_media_propagates_value_error(
        self, write_file, worker_pool, fake_conn, make_cursor
    ):
        fake_conn.execute.return_value = make_cursor([])
        path = write_file("r.csv", '99999,4,"no such media"\n')

        with pytest.raises(ValueError, match="MEDIA ID DOES NOT EXIST"):
            submit_reviews_threaded(path, 1, workers=1)
