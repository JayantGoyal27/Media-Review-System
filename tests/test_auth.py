"""Session handling (auth.py) and user account operations (user.py)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest
from psycopg import errors

import auth
import user as user_module
from user import user

pytestmark = pytest.mark.unit


@pytest.fixture
def session_file(tmp_path, monkeypatch):
    path = tmp_path / "session" / "token"
    monkeypatch.setenv("MEDIA_SESSION_FILE", str(path))
    return path


@pytest.fixture
def auth_redis(monkeypatch):
    client = MagicMock(name="redis_client")
    client.eval = AsyncMock(return_value=None)
    client.set = AsyncMock()
    monkeypatch.setattr(auth, "redis_client", client)
    return client


class TestSessionFile:
    def test_get_session_file_uses_env_override(self, session_file):
        assert auth.get_session_file() == session_file

    def test_get_session_file_defaults_to_home_directory(self, monkeypatch, tmp_path):
        monkeypatch.delenv("MEDIA_SESSION_FILE", raising=False)
        monkeypatch.setattr(auth.Path, "home", lambda: tmp_path)

        assert auth.get_session_file() == tmp_path / ".media-review" / "session"

    def test_save_session_token_creates_parent_and_writes_token(self, session_file):
        auth.save_session_token("abc123")

        assert session_file.read_text(encoding="utf-8") == "abc123"

    def test_read_session_token_missing_file_returns_none(self, session_file):
        assert auth.read_session_token() is None

    def test_read_session_token_strips_whitespace(self, session_file):
        session_file.parent.mkdir(parents=True)
        session_file.write_text("  abc123\n", encoding="utf-8")

        assert auth.read_session_token() == "abc123"

    def test_remove_session_token_missing_file_does_not_raise(self, session_file):
        auth.remove_session_token()

        assert not session_file.exists()


class TestValidateSession:
    def test_validate_session_without_token_returns_none_without_redis(self, session_file, auth_redis):
        assert asyncio.run(auth.validate_session()) is None
        auth_redis.eval.assert_not_awaited()

    def test_validate_session_valid_token_returns_int_user_id(self, session_file, auth_redis):
        auth.save_session_token("tok")
        auth_redis.eval.return_value = "1113"

        assert asyncio.run(auth.validate_session()) == 1113

    def test_validate_session_passes_token_and_ttl_to_script(self, session_file, auth_redis):
        auth.save_session_token("tok")

        asyncio.run(auth.validate_session())

        auth_redis.eval.assert_awaited_once_with(auth.VALIDATE_SESSION_SCRIPT, 1, auth.SESSION_KEY, "tok", auth.SESSION_TTL)

    def test_validate_session_rejected_token_returns_none(self, session_file, auth_redis):
        auth.save_session_token("stale")

        assert asyncio.run(auth.validate_session()) is None


class TestLoginLogout:
    def test_login_stores_session_in_redis_and_token_on_disk(self, session_file, auth_redis, monkeypatch):
        account = MagicMock(_id=1113, checkValidity=AsyncMock(return_value=True))
        monkeypatch.setattr(auth, "user", MagicMock(return_value=account))
        monkeypatch.setattr("builtins.input", lambda prompt: "  jayant  ")
        monkeypatch.setattr(auth.getpass, "getpass", lambda prompt: "pw")
        monkeypatch.setattr(auth.secrets, "token_urlsafe", lambda n: "fixed-token")

        asyncio.run(auth.login())

        auth_redis.set.assert_awaited_once_with(
            auth.SESSION_KEY, json.dumps({"user_id": 1113, "token": "fixed-token"}), ex=auth.SESSION_TTL
        )
        assert session_file.read_text(encoding="utf-8") == "fixed-token"

    def test_login_invalid_credentials_does_not_create_session(self, session_file, auth_redis, monkeypatch):
        account = MagicMock(checkValidity=AsyncMock(side_effect=ValueError("INVALID USERNAME OR PASSWORD")))
        monkeypatch.setattr(auth, "user", MagicMock(return_value=account))
        monkeypatch.setattr("builtins.input", lambda prompt: "jayant")
        monkeypatch.setattr(auth.getpass, "getpass", lambda prompt: "wrong")

        with pytest.raises(ValueError, match="INVALID USERNAME OR PASSWORD"):
            asyncio.run(auth.login())

        auth_redis.set.assert_not_awaited()
        assert not session_file.exists()

    def test_logout_with_token_deletes_redis_session_and_file(self, session_file, auth_redis):
        auth.save_session_token("tok")

        asyncio.run(auth.logout())

        auth_redis.eval.assert_awaited_once_with(auth.LOGOUT_SCRIPT, 1, auth.SESSION_KEY, "tok")
        assert not session_file.exists()

    def test_logout_without_token_skips_redis(self, session_file, auth_redis, capsys):
        asyncio.run(auth.logout())

        auth_redis.eval.assert_not_awaited()
        assert capsys.readouterr().out == "LOGOUT SUCCESSFUL\n"


class TestUser:
    @pytest.fixture
    def db(self, use_fake_pool, fake_conn):
        use_fake_pool(user_module)
        return fake_conn

    def test_check_validity_correct_password_sets_id(self, db, make_cursor):
        db.execute.return_value = make_cursor([(1113, "pw")])
        account = user("jayant", "pw")

        assert asyncio.run(account.checkValidity()) is True
        assert account._id == 1113

    @pytest.mark.parametrize("rows", [[], [(1113, "other")]], ids=["unknown-user", "wrong-password"])
    def test_check_validity_bad_credentials_raises_value_error(self, db, make_cursor, rows):
        db.execute.return_value = make_cursor(rows)

        with pytest.raises(ValueError, match="INVALID USERNAME OR PASSWORD"):
            asyncio.run(user("jayant", "pw").checkValidity())

    def test_add_user_returns_new_id(self, db, make_cursor):
        db.execute.return_value = make_cursor([(42,)])

        assert asyncio.run(user("new", "pw").addUser()) == 42

    def test_add_user_duplicate_username_raises_value_error(self, db):
        db.execute.side_effect = errors.UniqueViolation()

        with pytest.raises(ValueError, match="ALREADY TAKEN"):
            asyncio.run(user("taken", "pw").addUser())

    def test_fetch_review_prints_and_returns_reviews(self, db, make_cursor, capsys):
        db.execute.return_value = make_cursor([("suits", 5, "Sharp")])
        account = user("jayant", "pw")
        account._id = 1113

        result = asyncio.run(account.fetchReview())

        assert result == [("suits", 5, "Sharp")]
        assert capsys.readouterr().out == "NAME: suits | RATING: 5 | COMMENT: Sharp\n"

    def test_fetch_review_without_id_validates_first(self, db, make_cursor):
        db.execute.side_effect = [make_cursor([(1113, "pw")]), make_cursor([])]

        assert asyncio.run(user("jayant", "pw").fetchReview()) == []
        assert db.execute.await_args.args[1] == (1113,)

    def test_delete_user_removes_reviews_then_user(self, db, make_cursor):
        db.execute.side_effect = [make_cursor([(1113, "pw")]), make_cursor(), make_cursor([(1113,)])]

        assert asyncio.run(user("jayant", "pw").deleteUser()) is True
        assert ["DELETE FROM reviews" in c.args[0] for c in db.execute.await_args_list[1:]] == [True, False]

    def test_delete_user_missing_row_raises_value_error(self, db, make_cursor):
        db.execute.side_effect = [make_cursor([(1113, "pw")]), make_cursor(), make_cursor([])]

        with pytest.raises(ValueError, match="USER NOT FOUND"):
            asyncio.run(user("jayant", "pw").deleteUser())
