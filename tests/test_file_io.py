"""File and I/O handling for review and media import files."""

import asyncio
import random
from unittest.mock import AsyncMock

import pytest

import threading_reviews
from mediaFactory import MediaFactory
from threading_reviews import read_reviews, submit_reviews_threaded

pytestmark = pytest.mark.integration


@pytest.fixture
def large_reviews_csv(write_file):
    rng = random.Random(1234)
    lines = [f'{11212 + i % 60},{rng.randint(0, 5)},"Review number {i}, auto"' for i in range(200)]
    return write_file("large.csv", "\n".join(lines) + "\n")


class TestReviewFiles:
    def test_read_reviews_empty_file_returns_empty_list(self, write_file):
        assert read_reviews(write_file("empty.csv", ""), 1) == []

    def test_read_reviews_only_blank_lines_returns_empty_list(self, write_file):
        assert read_reviews(write_file("blank.csv", "\n\n\r\n"), 1) == []

    def test_read_reviews_missing_file_raises_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError, match="missing.csv"):
            read_reviews(tmp_path / "missing.csv", 1)

    def test_read_reviews_large_file_parses_every_line(self, large_reviews_csv):
        assert len(read_reviews(large_reviews_csv, 1)) == 200

    def test_read_reviews_crlf_line_endings_are_parsed(self, write_file):
        path = write_file("crlf.csv", '11213,5,"a"\r\n11214,4,"b"\r\n')

        assert [r[3] for r in read_reviews(path, 1)] == ["a", "b"]

    def test_read_reviews_utf8_comment_round_trips(self, write_file):
        comment = "Café — 東京 ✨ naïve"
        path = write_file("utf8.csv", f'11213,5,"{comment}"\n')

        assert read_reviews(path, 1)[0][3] == comment

    @pytest.mark.xfail(
        reason="BUG: file is opened with encoding='utf-8' instead of 'utf-8-sig', "
        "so a BOM (e.g. Excel export) makes the first row's media id unparseable",
    )
    def test_read_reviews_utf8_bom_first_row_is_parsed(self, write_file):
        path = write_file("bom.csv", '11213,5,"a"\n', encoding="utf-8-sig")

        assert len(read_reviews(path, 1)) == 1

    def test_submit_reviews_threaded_empty_file_returns_zero_without_db(self, write_file, mocker):
        create_pool = mocker.patch.object(threading_reviews, "create_pool")

        result = submit_reviews_threaded(write_file("empty.csv", ""), 1)

        assert result == (0, set())
        create_pool.assert_not_called()

    def test_submit_reviews_threaded_missing_file_raises_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            submit_reviews_threaded(tmp_path / "nope.csv", 1)


class TestMediaFiles:
    @pytest.fixture
    def create_media(self, mocker):
        return mocker.patch.object(MediaFactory, "createMedia", new=AsyncMock())

    def test_bulk_media_creation_empty_file_creates_nothing(self, write_file, create_media):
        asyncio.run(MediaFactory.bulkMediaCreation(write_file("media.txt", "")))

        create_media.assert_not_awaited()

    def test_bulk_media_creation_missing_file_raises_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            asyncio.run(MediaFactory.bulkMediaCreation(tmp_path / "missing.txt"))

    def test_bulk_media_creation_utf8_name_is_passed_unchanged(self, write_file, create_media):
        path = write_file("media.txt", '"amélie","movie","romance"\n')

        asyncio.run(MediaFactory.bulkMediaCreation(path))

        create_media.assert_awaited_once_with("amélie", "movie", "romance")

    def test_bulk_media_creation_large_file_queues_every_row(self, write_file, create_media):
        lines = "".join(f'"title {i}","movie","drama"\n' for i in range(150))

        asyncio.run(MediaFactory.bulkMediaCreation(write_file("media.txt", lines)))

        assert create_media.await_count == 150
