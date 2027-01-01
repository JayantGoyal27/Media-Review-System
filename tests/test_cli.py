"""Command-line argument parsing (cli.py)."""

import pytest

from src.services.cli import create_parser, parse_args

pytestmark = pytest.mark.unit


def parse(*argv):
    return create_parser().parse_args(list(argv))


@pytest.mark.simple
class TestCommandsExist:
    @pytest.mark.parametrize(
        "argv",
        [
            ["login"],
            ["logout"],
            ["signup"],
            ["get-all-media"],
            ["favorite"],
            ["recommend"],
        ],
    )
    def test_command_without_options_is_accepted(self, argv):
        assert parse(*argv).command == argv[0]

    def test_no_command_exits(self):
        with pytest.raises(SystemExit):
            parse()

    def test_unknown_command_exits(self):
        with pytest.raises(SystemExit):
            parse("delete-everything")


@pytest.mark.simple
class TestDefaults:
    def test_profile_defaults_to_default(self):
        assert parse("login").profile == "default"

    def test_add_review_comment_defaults_to_empty(self):
        assert parse("add-review", "--mid", "1", "--rating", "4").comment == ""

    def test_list_reviews_k_defaults_to_none(self):
        assert parse("list-reviews", "--name", "suits").k is None

    def test_bulk_reviews_workers_defaults_to_four(self):
        assert parse("bulk-reviews", "--file", "r.csv").workers == 4

    def test_recommend_top_defaults_to_ten(self):
        assert parse("recommend").top == 10


@pytest.mark.simple
class TestProfileOption:
    def test_profile_is_read_before_command(self):
        args = parse("--profile", "alice", "login")

        assert (args.profile, args.command) == ("alice", "login")

    def test_profile_works_with_protected_command(self):
        args = parse("--profile", "bob", "add-review", "--mid", "5", "--rating", "3")

        assert (args.profile, args.mid, args.rating) == ("bob", 5, 3)

    def test_profile_after_command_is_rejected(self):
        with pytest.raises(SystemExit):
            parse("login", "--profile", "alice")


@pytest.mark.simple
class TestValidValues:
    @pytest.mark.parametrize("rating", ["0", "3", "5"])
    def test_add_review_valid_rating_is_accepted(self, rating):
        assert parse("add-review", "--mid", "1", "--rating", rating).rating == int(rating)

    @pytest.mark.parametrize("media_type", ["movie", "song", "show"])
    def test_add_media_valid_type_is_accepted(self, media_type):
        assert parse("add-media", "--type", media_type, "--name", "x", "--genre", "g").type == media_type

    @pytest.mark.parametrize("media_type", ["movies", "songs", "webshows"])
    def test_list_media_valid_view_is_accepted(self, media_type):
        assert parse("list-media", "--type", media_type).type == media_type


@pytest.mark.intermediate
class TestOptionValidation:
    @pytest.mark.parametrize("rating", ["6", "-1", "4.5", "five"])
    def test_add_review_invalid_rating_exits(self, rating):
        with pytest.raises(SystemExit):
            parse("add-review", "--mid", "1", "--rating", rating)

    def test_add_review_non_numeric_media_id_exits(self):
        with pytest.raises(SystemExit):
            parse("add-review", "--mid", "abc", "--rating", "4")

    def test_add_media_plural_type_exits(self):
        with pytest.raises(SystemExit):
            parse("add-media", "--type", "movies", "--name", "x", "--genre", "g")

    def test_list_media_singular_type_exits(self):
        with pytest.raises(SystemExit):
            parse("list-media", "--type", "movie")

    @pytest.mark.parametrize(
        "argv",
        [
            ["add-media", "--name", "x", "--genre", "g"],
            ["bulk-media"],
            ["bulk-reviews"],
            ["list-reviews"],
            ["addfavorite"],
            ["removeFavorite"],
            ["notification"],
        ],
    )
    def test_missing_required_option_exits(self, argv):
        with pytest.raises(SystemExit):
            parse(*argv)

    def test_workers_must_be_integer(self):
        with pytest.raises(SystemExit):
            parse("bulk-reviews", "--file", "r.csv", "--workers", "many")


@pytest.mark.simple
def test_parse_args_reads_sys_argv(monkeypatch):
    monkeypatch.setattr("sys.argv", ["main.py", "--profile", "p1", "notification", "--mid", "12"])

    args = parse_args()

    assert (args.profile, args.command, args.mid) == ("p1", "notification", 12)
