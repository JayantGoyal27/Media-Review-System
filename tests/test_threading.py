"""Multithreaded bulk review import: create_batches, process_review_batch, submit_reviews_threaded."""

import threading

import pytest

import src.reviewfactory.threading_reviews as threading_reviews
from conftest import review_responder
from src.reviewfactory.threading_reviews import create_batches, process_review_batch, submit_reviews_threaded

KNOWN = {11212: "song a", 11213: "song b", 11214: "song c", 11215: "song d"}


@pytest.mark.unit
@pytest.mark.simple
class TestCreateBatches:
    def test_reviews_are_split_round_robin(self):
        assert create_batches([1, 2, 3, 4, 5], 2) == [[1, 3, 5], [2, 4]]

    def test_one_worker_gets_everything(self):
        assert create_batches([1, 2, 3], 1) == [[1, 2, 3]]

    def test_more_workers_than_reviews_skips_empty_batches(self):
        assert create_batches([1, 2], 5) == [[1], [2]]

    def test_empty_list_gives_no_batches(self):
        assert create_batches([], 4) == []

    def test_every_review_is_in_exactly_one_batch(self):
        reviews = list(range(23))

        batches = create_batches(reviews, 4)

        assert sorted(r for b in batches for r in b) == reviews


@pytest.mark.unit
@pytest.mark.advanced
class TestProcessBatch:
    def test_batch_saves_known_reviews(self, thread_connections):
        thread_connections.responder = review_responder(KNOWN)

        saved, media = process_review_batch([(1, 11212, 5, "a"), (1, 11213, 4, "b")])

        assert (saved, media) == (2, {"song a", "song b"})

    def test_batch_uses_one_connection(self, thread_connections):
        thread_connections.responder = review_responder(KNOWN)

        process_review_batch([(1, 11212, 5, "a"), (1, 11213, 4, "b")])

        assert len(thread_connections.created) == 1

    def test_batch_connects_with_database_url(self, thread_connections):
        process_review_batch([])

        assert thread_connections.urls == [threading_reviews.DATABASE_URL]

    def test_connection_is_closed_after_batch(self, thread_connections):
        process_review_batch([])

        assert thread_connections.created[0].closed

    def test_unknown_media_row_is_skipped(self, thread_connections, logs):
        thread_connections.responder = review_responder(KNOWN)

        saved, media = process_review_batch([(1, 999, 5, "x"), (1, 11212, 4, "ok")])

        assert (saved, media) == (1, {"song a"})
        assert "REVIEW SKIPPED" in logs.text

    def test_database_error_propagates_and_rolls_back(self, thread_connections):
        import psycopg

        thread_connections.responder = lambda q, p: psycopg.OperationalError("db down")

        with pytest.raises(psycopg.OperationalError):
            process_review_batch([(1, 11212, 5, "a")])

        assert thread_connections.created[0].rollbacks == 1

    def test_processed_row_logs_thread_name(self, thread_connections, logs):
        thread_connections.responder = review_responder(KNOWN)

        process_review_batch([(1, 11212, 5, "a")])

        assert f"thread={threading.current_thread().name}" in logs.text


@pytest.mark.integration
@pytest.mark.advanced
class TestSubmitReviews:
    def test_workers_below_one_raises(self, write_file):
        with pytest.raises(ValueError, match="workers"):
            submit_reviews_threaded(write_file("r.csv", '1,1,"a"\n'), 1, workers=0)

    def test_empty_file_returns_zero_without_connecting(self, write_file, thread_connections):
        result = submit_reviews_threaded(write_file("r.csv", ""), 1)

        assert result == (0, set())
        assert thread_connections.created == []

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            submit_reviews_threaded(tmp_path / "nope.csv", 1)

    def test_returns_saved_count_and_media_names(self, write_file, thread_connections):
        thread_connections.responder = review_responder(KNOWN)
        path = write_file("r.csv", '11212,5,"a"\n11213,4,"b"\n11214,3,"c"\n')

        assert submit_reviews_threaded(path, 1, workers=2) == (3, {"song a", "song b", "song c"})

    def test_saved_count_excludes_skipped_rows(self, write_file, thread_connections):
        thread_connections.responder = review_responder(KNOWN)
        path = write_file("r.csv", '11212,5,"a"\n999,4,"unknown"\n11213,9,"bad rating"\n')

        saved, _ = submit_reviews_threaded(path, 1, workers=2)

        assert saved == 1

    def test_one_connection_per_non_empty_batch(self, write_file, thread_connections):
        thread_connections.responder = review_responder(KNOWN)
        path = write_file("r.csv", '11212,5,"a"\n11213,4,"b"\n')

        submit_reviews_threaded(path, 1, workers=4)

        assert len(thread_connections.created) == 2


@pytest.mark.integration
@pytest.mark.advanced
class TestConcurrency:
    def test_batches_run_on_worker_threads(self, write_file, monkeypatch):
        names = set()

        def fake_batch(reviews):
            names.add(threading.current_thread().name)
            return len(reviews), set()

        monkeypatch.setattr(threading_reviews, "process_review_batch", fake_batch)
        path = write_file("r.csv", "".join(f'{i},4,"x"\n' for i in range(8)))

        submit_reviews_threaded(path, 1, workers=4)

        assert names and all(n.startswith("ThreadPoolExecutor") for n in names)

    def test_batches_overlap_in_time(self, write_file, monkeypatch):
        # Every batch waits at the barrier: this only finishes if all 3 run at once.
        barrier = threading.Barrier(3, timeout=5)

        def fake_batch(reviews):
            barrier.wait()
            return len(reviews), set()

        monkeypatch.setattr(threading_reviews, "process_review_batch", fake_batch)
        path = write_file("r.csv", "".join(f'{i},4,"x"\n' for i in range(6)))

        assert submit_reviews_threaded(path, 1, workers=3)[0] == 6

    def test_error_in_one_thread_reaches_caller(self, write_file, monkeypatch):
        def fake_batch(reviews):
            if reviews[0][1] == 1:
                raise RuntimeError("batch failed")
            return len(reviews), set()

        monkeypatch.setattr(threading_reviews, "process_review_batch", fake_batch)
        path = write_file("r.csv", '0,4,"x"\n1,4,"x"\n')

        with pytest.raises(RuntimeError, match="batch failed"):
            submit_reviews_threaded(path, 1, workers=2)

    def test_large_import_saves_every_row(self, write_file, thread_connections):
        known = {m: f"media {m}" for m in range(100)}
        thread_connections.responder = review_responder(known)
        path = write_file("r.csv", "".join(f'{i % 100},{i % 6},"r{i}"\n' for i in range(500)))

        saved, media = submit_reviews_threaded(path, 1, workers=4)

        assert (saved, len(media)) == (500, 100)
