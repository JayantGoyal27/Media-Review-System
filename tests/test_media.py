"""Media validation and creation: mediaFactory, review_repository, CLI choices."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, call

import pytest

import mediaFactory
from cli import create_parser
from mediaFactory import MediaFactory
from review_repository import insert_review

VALID_TYPES = ["song", "movie", "show"]
VALID_GENRES = ["pop", "action", "sci-fi", "romance", "rock", "thriller", "drama", "comedy"]


@pytest.mark.unit
class TestCreateMedia:
    def test_create_media_new_media_inserts_lowercased_values(self, use_fake_pool, fake_conn, make_cursor):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([(11214,)])

        asyncio.run(MediaFactory.createMedia("Life Is Real", "SONG", "Pop"))

        assert fake_conn.execute.await_args.args[1] == ("life is real", "song", "pop")

    def test_create_media_new_media_prints_assigned_id(self, use_fake_pool, fake_conn, make_cursor, capsys):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([(11214,)])

        asyncio.run(MediaFactory.createMedia("life is real", "song", "pop"))

        assert capsys.readouterr().out == "MEDIA CREATED : ID : 11214\n"

    def test_create_media_duplicate_prints_already_exists(self, use_fake_pool, fake_conn, make_cursor, capsys):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([])

        asyncio.run(MediaFactory.createMedia("life is real", "song", "pop"))

        assert capsys.readouterr().out == "MEDIA ALREADY EXISTS\n"

    def test_create_media_insert_uses_on_conflict_do_nothing(self, use_fake_pool, fake_conn, make_cursor):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([(1,)])

        asyncio.run(MediaFactory.createMedia("a", "song", "pop"))

        assert "ON CONFLICT (name, type) DO NOTHING" in fake_conn.execute.await_args.args[0]

    @pytest.mark.xfail(
        reason="BUG: MediaFactory.createMedia does not validate type; the "
        "'except KeyError' branch is dead code and invalid types reach the DB",
    )
    def test_create_media_invalid_type_raises_value_error(self, use_fake_pool, fake_conn, make_cursor):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([(1,)])

        with pytest.raises(ValueError, match="podcast"):
            asyncio.run(MediaFactory.createMedia("a", "podcast", "pop"))

    @pytest.mark.xfail(
        reason="BUG: MediaFactory.createMedia does not validate genre against the "
        "allowed list (pop, action, sci-fi, romance, rock, thriller, drama, comedy)",
    )
    def test_create_media_invalid_genre_raises_value_error(self, use_fake_pool, fake_conn, make_cursor):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([(1,)])

        with pytest.raises(ValueError, match="jazz"):
            asyncio.run(MediaFactory.createMedia("a", "song", "jazz"))


@pytest.mark.unit
class TestMediaCliValidation:
    @pytest.mark.parametrize("media_type", VALID_TYPES)
    def test_add_media_parser_valid_type_is_accepted(self, media_type):
        args = create_parser().parse_args(["add-media", "--type", media_type, "--name", "x", "--genre", "pop"])

        assert args.type == media_type

    @pytest.mark.parametrize("media_type", ["podcast", "movies", "Song", ""])
    def test_add_media_parser_invalid_type_exits(self, media_type):
        with pytest.raises(SystemExit):
            create_parser().parse_args(["add-media", "--type", media_type, "--name", "x", "--genre", "pop"])

    @pytest.mark.parametrize("genre", VALID_GENRES)
    def test_add_media_parser_valid_genre_is_accepted(self, genre):
        args = create_parser().parse_args(["add-media", "--type", "song", "--name", "x", "--genre", genre])

        assert args.genre == genre

    @pytest.mark.xfail(reason="BUG: --genre has no 'choices'; any genre string is accepted")
    def test_add_media_parser_invalid_genre_exits(self):
        with pytest.raises(SystemExit):
            create_parser().parse_args(["add-media", "--type", "song", "--name", "x", "--genre", "jazz"])


@pytest.mark.integration
class TestBulkMediaCreation:
    def test_bulk_media_creation_valid_rows_are_created_in_order(self, write_file, mocker):
        create = mocker.patch.object(MediaFactory, "createMedia", new=AsyncMock())
        path = write_file("media.txt", '"doomsday","movie","action"\n\n"life is real","song","pop"\n')

        asyncio.run(MediaFactory.bulkMediaCreation(path))

        assert create.await_args_list == [call("doomsday", "movie", "action"), call("life is real", "song", "pop")]

    @pytest.mark.parametrize("bad_row", ['"only","two"', '"a","movie","action","extra"'])
    def test_bulk_media_creation_wrong_field_count_raises_value_error(self, write_file, mocker, bad_row):
        mocker.patch.object(MediaFactory, "createMedia", new=AsyncMock())
        path = write_file("media.txt", bad_row + "\n")

        with pytest.raises(ValueError, match="this is a value error"):
            asyncio.run(MediaFactory.bulkMediaCreation(path))

    def test_bulk_media_creation_invalid_row_creates_nothing(self, write_file, mocker):
        create = mocker.patch.object(MediaFactory, "createMedia", new=MagicMock(return_value=None))
        path = write_file("media.txt", '"ok","movie","action"\n"broken"\n')

        with pytest.raises(ValueError):
            asyncio.run(MediaFactory.bulkMediaCreation(path))

        assert create.call_count == 1  # queued but never awaited: gather is not reached

    def test_bulk_media_creation_duplicate_rows_report_already_exists(
        self, write_file, use_fake_pool, fake_conn, make_cursor, capsys
    ):
        use_fake_pool(mediaFactory)
        fake_conn.execute.side_effect = [make_cursor([(11214,)]), make_cursor([])]
        path = write_file("media.txt", '"life is real","song","pop"\n"life is real","song","pop"\n')

        asyncio.run(MediaFactory.bulkMediaCreation(path))

        assert sorted(capsys.readouterr().out.splitlines()) == ["MEDIA ALREADY EXISTS", "MEDIA CREATED : ID : 11214"]


@pytest.mark.unit
class TestDeleteMedia:
    def test_delete_media_existing_media_uses_lowercased_filters(self, use_fake_pool, fake_conn, make_cursor, capsys):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([(11214,)])

        asyncio.run(MediaFactory.deleteMedia("Life Is Real", "Song", "POP"))

        assert fake_conn.execute.await_args.args[1] == ("life is real", "song", "pop")
        assert capsys.readouterr().out == "11214\n"

    @pytest.mark.xfail(
        reason="BUG: deleting a non-existent media subscripts None and raises TypeError "
        "instead of a clear ValueError",
        raises=TypeError,
    )
    def test_delete_media_missing_media_raises_value_error(self, use_fake_pool, fake_conn, make_cursor):
        use_fake_pool(mediaFactory)
        fake_conn.execute.return_value = make_cursor([])

        with pytest.raises(ValueError):
            asyncio.run(MediaFactory.deleteMedia("ghost", "movie", "drama"))


@pytest.mark.unit
class TestInsertReviewValidation:
    def test_insert_review_unknown_media_raises_value_error(self, fake_conn, make_cursor):
        fake_conn.execute.return_value = make_cursor([])

        with pytest.raises(ValueError, match="MEDIA ID DOES NOT EXIST: 99999"):
            asyncio.run(insert_review(fake_conn, 1, 99999, 4, "x"))

    def test_insert_review_unknown_media_does_not_insert(self, fake_conn, make_cursor):
        fake_conn.execute.return_value = make_cursor([])

        with pytest.raises(ValueError):
            asyncio.run(insert_review(fake_conn, 1, 99999, 4, "x"))

        assert fake_conn.execute.await_count == 1

    def test_insert_review_existing_media_returns_media_name(self, fake_conn, make_cursor):
        fake_conn.execute.return_value = make_cursor([("life is real",)])

        assert asyncio.run(insert_review(fake_conn, 1, 11214, 4, "x")) == "life is real"

    def test_insert_review_existing_media_inserts_review_values(self, fake_conn, make_cursor):
        fake_conn.execute.return_value = make_cursor([("life is real",)])

        asyncio.run(insert_review(fake_conn, 1, 11214, 4, "Nice, really"))

        assert fake_conn.execute.await_args.args[1] == (1, 11214, 4, "Nice, really")

    @pytest.mark.parametrize("rating", [-1, 6, 100])
    def test_insert_review_rating_out_of_range_raises_before_query(self, fake_conn, rating):
        with pytest.raises(ValueError, match="Rating must be between 0 and 5"):
            asyncio.run(insert_review(fake_conn, 1, 11214, rating, "x"))

        fake_conn.execute.assert_not_awaited()

    @pytest.mark.parametrize("rating", [0, 5])
    def test_insert_review_boundary_rating_is_accepted(self, fake_conn, make_cursor, rating):
        fake_conn.execute.return_value = make_cursor([("m",)])

        assert asyncio.run(insert_review(fake_conn, 1, 11214, rating, "x")) == "m"
