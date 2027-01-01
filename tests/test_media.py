"""Media and favorites: mediaFactory.py (sync commands + async bulk import)."""

import asyncio

import pytest
from psycopg import errors

import src.mediafactory.mediaFactory as mediaFactory
from conftest import FakeAsyncPool
from src.mediafactory.mediaFactory import MediaFactory

pytestmark = pytest.mark.unit


@pytest.fixture
def async_pool(monkeypatch):
    pool = FakeAsyncPool()
    monkeypatch.setattr(mediaFactory, "pool", pool)
    return pool


def bulk(path):
    asyncio.run(MediaFactory.bulkMediaCreation(path))


@pytest.mark.simple
class TestCreateMedia:
    def test_new_media_prints_id(self, db, capsys):
        db.responses = [[(77,)]]

        MediaFactory.createMedia("Inception", "movie", "sci-fi")

        assert "MEDIA CREATED : ID : 77" in capsys.readouterr().out

    def test_existing_media_prints_already_exists(self, db, capsys):
        db.responses = [[]]

        MediaFactory.createMedia("Inception", "movie", "sci-fi")

        assert "MEDIA ALREADY EXISTS" in capsys.readouterr().out

    def test_values_are_lowercased(self, db):
        db.responses = [[(1,)]]

        MediaFactory.createMedia("InCePtIoN", "MOVIE", "Sci-Fi")

        assert db.calls[0][1] == ("inception", "movie", "sci-fi")

    def test_insert_runs_in_a_transaction(self, db):
        MediaFactory.createMedia("x", "movie", "g")

        assert db.transactions == 1


@pytest.mark.simple
class TestFavorites:
    def test_add_new_favorite(self, db, capsys):
        db.responses = [[], []]

        MediaFactory.addfavorite(1, 12)

        assert "12 : ADDED IN YOUR FAVORITE" in capsys.readouterr().out

    def test_add_existing_favorite(self, db, capsys):
        db.responses = [[(5,)]]

        MediaFactory.addfavorite(1, 12)

        assert "ALREADY IN YOU FAVORITE" in capsys.readouterr().out

    def test_remove_favorite(self, db, capsys):
        db.responses = [[(5,)]]

        MediaFactory.removefavorite(1, 12)

        assert "12 : REMOVED FROM YOUR FAVORITES" in capsys.readouterr().out

    def test_remove_missing_favorite(self, db, capsys):
        db.responses = [[]]

        MediaFactory.removefavorite(1, 12)

        assert "ALREADY NOT IN YOUR FAVORITES" in capsys.readouterr().out

    def test_list_no_favorites(self, db, capsys):
        db.responses = [[]]

        MediaFactory.favorite(1)

        assert "NO FAVORITES FOUND" in capsys.readouterr().out


@pytest.mark.intermediate
class TestFavoriteDetails:
    def test_add_favorite_unknown_media_raises_value_error(self, db):
        db.responses = [[], errors.ForeignKeyViolation("fk")]

        with pytest.raises(ValueError, match="MEDIA ID DOES NOT EXIST: 999"):
            MediaFactory.addfavorite(1, 999)

    def test_add_favorite_unknown_media_rolls_back(self, db):
        db.responses = [[], errors.ForeignKeyViolation("fk")]

        with pytest.raises(ValueError):
            MediaFactory.addfavorite(1, 999)

        assert db.rollbacks == 1

    def test_add_favorite_inserts_user_and_media(self, db):
        db.responses = [[], []]

        MediaFactory.addfavorite(3, 12)

        assert db.calls[1][1] == (3, 12)

    def test_list_favorites_queries_each_view(self, db, mocker):
        db.responses = [[(11,), (12,)]]
        fetch = mocker.patch.object(mediaFactory, "fetchmedia")

        MediaFactory.favorite(1)

        assert [c.args for c in fetch.call_args_list] == [
            ("movies", [11, 12]),
            ("songs", [11, 12]),
            ("webshows", [11, 12]),
        ]

    def test_favorites_are_filtered_by_user(self, db):
        db.responses = [[]]

        MediaFactory.favorite(42)

        assert db.calls[0][1] == (42,)


@pytest.mark.intermediate
class TestDeleteMedia:
    def test_delete_existing_media_prints_id(self, db, capsys):
        db.responses = [[(9,)]]

        MediaFactory.deleteMedia("X", "movie", "drama")

        assert "9" in capsys.readouterr().out

    def test_delete_missing_media_raises(self, db):
        db.responses = [[]]

        with pytest.raises(ValueError, match="MEDIA NOT FOUND"):
            MediaFactory.deleteMedia("X", "movie", "drama")

    def test_delete_lowercases_arguments(self, db):
        db.responses = [[(9,)]]

        MediaFactory.deleteMedia("X", "MOVIE", "Drama")

        assert db.calls[0][1] == ("x", "movie", "drama")


@pytest.mark.intermediate
class TestBulkMedia:
    def test_every_row_is_inserted(self, write_file, async_pool, capsys):
        bulk(write_file("m.csv", "a,movie,drama\nb,song,pop\nc,show,comedy\n"))

        assert len(async_pool.conn.calls) == 3
        assert "BULK MEDIA DONE: 3 OK, 0 FAILED" in capsys.readouterr().out

    def test_rows_are_lowercased(self, write_file, async_pool):
        bulk(write_file("m.csv", "Amélie,MOVIE,Romance\n"))

        assert async_pool.conn.calls[0][1] == ("amélie", "movie", "romance")

    def test_empty_file_inserts_nothing(self, write_file, async_pool, capsys):
        bulk(write_file("m.csv", ""))

        assert async_pool.conn.calls == []
        assert "0 OK, 0 FAILED" in capsys.readouterr().out

    def test_blank_lines_are_ignored(self, write_file, async_pool):
        bulk(write_file("m.csv", "\na,movie,drama\n\n"))

        assert len(async_pool.conn.calls) == 1

    @pytest.mark.parametrize("bad_row", ["only,two", "a,b,c,d", "single"])
    def test_wrong_column_count_is_skipped(self, write_file, async_pool, capsys, bad_row):
        bulk(write_file("m.csv", f"{bad_row}\nok,movie,drama\n"))

        out = capsys.readouterr().out
        assert "SKIPPING ROW 1" in out
        assert len(async_pool.conn.calls) == 1

    def test_missing_file_raises(self, tmp_path, async_pool):
        with pytest.raises(FileNotFoundError):
            bulk(tmp_path / "missing.csv")

    def test_existing_media_is_reported(self, write_file, monkeypatch, capsys):
        monkeypatch.setattr(mediaFactory, "pool", FakeAsyncPool(lambda params: []))

        bulk(write_file("m.csv", "a,movie,drama\n"))

        assert "MEDIA ALREADY EXISTS" in capsys.readouterr().out


@pytest.mark.advanced
class TestBulkMediaFailures:
    def test_one_failing_row_does_not_stop_others(self, write_file, monkeypatch, capsys):
        def responder(params):
            if params[1] == "cartoon":
                return errors.CheckViolation("media_type_check")
            return [(1,)]

        monkeypatch.setattr(mediaFactory, "pool", FakeAsyncPool(responder))

        bulk(write_file("m.csv", "a,movie,drama\nb,cartoon,kids\nc,song,pop\n"))

        assert "BULK MEDIA DONE: 2 OK, 1 FAILED" in capsys.readouterr().out

    def test_failed_rows_are_logged(self, write_file, monkeypatch, logs):
        monkeypatch.setattr(mediaFactory, "pool", FakeAsyncPool(lambda p: errors.CheckViolation("bad type")))

        bulk(write_file("m.csv", "a,cartoon,kids\n"))

        assert "BULK MEDIA ROW FAILED" in logs.text

    def test_inserts_run_concurrently(self, write_file, monkeypatch):
        state = {"running": 0, "peak": 0}

        class SlowConn:
            calls = []

            async def execute(self, query, params=None):
                state["running"] += 1
                state["peak"] = max(state["peak"], state["running"])
                await asyncio.sleep(0.01)
                state["running"] -= 1

                class Cur:
                    async def fetchone(self):
                        return (1,)

                return Cur()

        pool = FakeAsyncPool()
        pool.conn = SlowConn()
        monkeypatch.setattr(mediaFactory, "pool", pool)

        bulk(write_file("m.csv", "".join(f"m{i},movie,drama\n" for i in range(10))))

        assert state["peak"] > 1

    def test_large_bulk_file(self, write_file, async_pool, capsys):
        bulk(write_file("m.csv", "".join(f"title {i},movie,drama\n" for i in range(300))))

        assert "BULK MEDIA DONE: 300 OK, 0 FAILED" in capsys.readouterr().out
