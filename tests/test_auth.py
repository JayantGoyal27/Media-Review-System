"""Sessions and multi-user login: auth.py."""

import pytest
import redis

import src.auth.auth as auth
from src.auth.auth import (
    SESSION_TTL,
    get_session_file,
    login,
    logout,
    read_session_token,
    remove_session_token,
    save_session_token,
    session_key,
    signup,
    validate_session,
)

pytestmark = pytest.mark.unit


@pytest.fixture
def fake_account(monkeypatch):
    """Replace the user class: checkValidity succeeds and sets an id per username."""
    ids = {"jayant": 1111, "arpit": 1113}

    class FakeUser:
        def __init__(self, username, password):
            self.username, self.password = username, password
            self._id = None

        def checkValidity(self):
            if self.password != "ok":
                raise ValueError("INVALID USERNAME OR PASSWORD")
            self._id = ids.get(self.username, 1)
            return True

        def addUser(self):
            self._id = 42
            return self._id

    monkeypatch.setattr(auth, "user", FakeUser)
    return FakeUser


@pytest.fixture
def prompts(monkeypatch):
    """Feed username/password answers to input() and getpass()."""
    def _set(username, password):
        monkeypatch.setattr("builtins.input", lambda prompt="": username)
        monkeypatch.setattr(auth.getpass, "getpass", lambda prompt="": password)
    return _set


def start_session(fake_redis, profile, user_id, token=None):
    token = token or f"token-{profile}"
    fake_redis.set(session_key(token), user_id, ex=SESSION_TTL)
    save_session_token(token, profile)
    return token


@pytest.mark.simple
class TestSessionFiles:
    def test_session_key_has_prefix(self):
        assert session_key("abc") == "session:abc"

    def test_default_profile_file_name(self, session_dir):
        assert get_session_file() == session_dir / "session_default"

    def test_named_profile_file_name(self, session_dir):
        assert get_session_file("alice") == session_dir / "session_alice"

    def test_save_then_read_token(self, session_dir):
        save_session_token("tok", "alice")

        assert read_session_token("alice") == "tok"

    def test_read_missing_token_returns_none(self, session_dir):
        assert read_session_token("nobody") is None

    def test_remove_token_deletes_file(self, session_dir):
        save_session_token("tok", "alice")

        remove_session_token("alice")

        assert not get_session_file("alice").exists()

    def test_remove_missing_token_does_not_fail(self, session_dir):
        remove_session_token("ghost")


@pytest.mark.intermediate
class TestProfileRules:
    @pytest.mark.parametrize("profile", ["alice", "user_1", "A-B", "123"])
    def test_valid_profile_names(self, session_dir, profile):
        assert get_session_file(profile).name == f"session_{profile}"

    @pytest.mark.parametrize("profile", ["../evil", "a b", "", "x/y", "name!"])
    def test_invalid_profile_names_are_rejected(self, session_dir, profile):
        with pytest.raises(ValueError, match="PROFILE"):
            get_session_file(profile)

    def test_env_variable_overrides_profile(self, tmp_path, monkeypatch):
        custom = tmp_path / "custom_session"
        monkeypatch.setenv("MEDIA_SESSION_FILE", str(custom))

        assert get_session_file("alice") == custom

    def test_token_is_stripped_when_read(self, session_dir):
        session_dir.mkdir(parents=True)
        (session_dir / "session_alice").write_text("tok\n", encoding="utf-8")

        assert read_session_token("alice") == "tok"


@pytest.mark.intermediate
class TestValidateSession:
    def test_no_token_file_returns_none(self, session_dir, fake_redis):
        assert validate_session("alice") is None

    def test_valid_session_returns_user_id(self, session_dir, fake_redis):
        start_session(fake_redis, "alice", 1111)

        assert validate_session("alice") == 1111

    def test_expired_session_returns_none(self, session_dir, fake_redis):
        token = start_session(fake_redis, "alice", 1111)
        fake_redis.delete(session_key(token))

        assert validate_session("alice") is None

    def test_validation_renews_ttl(self, session_dir, fake_redis):
        token = start_session(fake_redis, "alice", 1111)
        fake_redis.ttl[session_key(token)] = 5

        validate_session("alice")

        assert fake_redis.ttl[session_key(token)] == SESSION_TTL

    def test_redis_down_raises_connection_error(self, session_dir, fake_redis):
        start_session(fake_redis, "alice", 1111)
        fake_redis.fail_with = redis.ConnectionError("down")

        with pytest.raises(redis.ConnectionError):
            validate_session("alice")


@pytest.mark.intermediate
class TestLoginLogout:
    def test_login_creates_session_for_user(self, session_dir, fake_redis, fake_account, prompts):
        prompts("jayant", "ok")

        login("p1")

        assert validate_session("p1") == 1111

    def test_login_strips_username(self, session_dir, fake_redis, fake_account, prompts, capsys):
        prompts("  jayant  ", "ok")

        login("p1")

        assert "LOGIN SUCCESSFUL: jayant" in capsys.readouterr().out

    def test_login_sets_session_ttl(self, session_dir, fake_redis, fake_account, prompts):
        prompts("jayant", "ok")

        login("p1")

        assert list(fake_redis.ttl.values()) == [SESSION_TTL]

    def test_wrong_password_creates_no_session(self, session_dir, fake_redis, fake_account, prompts):
        prompts("jayant", "bad")

        with pytest.raises(ValueError):
            login("p1")

        assert (fake_redis.data, read_session_token("p1")) == ({}, None)

    def test_logout_removes_session(self, session_dir, fake_redis):
        start_session(fake_redis, "alice", 1111)

        logout("alice")

        assert (fake_redis.data, validate_session("alice")) == ({}, None)

    def test_logout_without_session_succeeds(self, session_dir, fake_redis, capsys):
        logout("nobody")

        assert "LOGOUT SUCCESSFUL" in capsys.readouterr().out

    def test_signup_reports_success(self, fake_account, prompts, capsys):
        prompts(" newuser ", "pw")

        signup()

        assert "newuser : USER ADDED SUCCESSFULLY" in capsys.readouterr().out


@pytest.mark.advanced
class TestMultipleUsers:
    def test_two_profiles_are_logged_in_at_once(self, session_dir, fake_redis, fake_account, prompts):
        prompts("jayant", "ok")
        login("t1")
        prompts("arpit", "ok")
        login("t2")

        assert (validate_session("t1"), validate_session("t2")) == (1111, 1113)

    def test_logout_of_one_profile_keeps_the_other(self, session_dir, fake_redis, fake_account, prompts):
        prompts("jayant", "ok")
        login("t1")
        prompts("arpit", "ok")
        login("t2")

        logout("t1")

        assert (validate_session("t1"), validate_session("t2")) == (None, 1113)

    def test_relogin_on_same_profile_replaces_old_session(self, session_dir, fake_redis, fake_account, prompts):
        prompts("jayant", "ok")
        login("t1")
        prompts("arpit", "ok")
        login("t1")

        assert (len(fake_redis.data), validate_session("t1")) == (1, 1113)

    def test_each_login_gets_a_unique_token(self, session_dir, fake_redis, fake_account, prompts):
        prompts("jayant", "ok")
        login("t1")
        login("t2")

        assert read_session_token("t1") != read_session_token("t2")

    def test_stolen_token_of_other_profile_is_not_shared(self, session_dir, fake_redis):
        start_session(fake_redis, "t1", 1111)

        assert validate_session("t2") is None
