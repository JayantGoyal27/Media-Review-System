"""Accounts and Argon2 password hashing: user.py."""

import pytest
from psycopg import errors

from src.auth.user import hasher, user, verify_password

pytestmark = pytest.mark.unit


@pytest.fixture(scope="module")
def stored_hash():
    return hasher.hash("s3cret")


@pytest.mark.simple
class TestVerifyPassword:
    def test_correct_password_matches_hash(self, stored_hash):
        assert verify_password(stored_hash, "s3cret") is True

    def test_wrong_password_does_not_match_hash(self, stored_hash):
        assert verify_password(stored_hash, "nope") is False

    def test_hash_is_argon2id(self, stored_hash):
        assert stored_hash.startswith("$argon2id$")

    def test_hash_does_not_contain_password(self, stored_hash):
        assert "s3cret" not in stored_hash

    def test_legacy_plaintext_match(self):
        assert verify_password("plain123", "plain123") is True

    def test_legacy_plaintext_mismatch(self):
        assert verify_password("plain123", "plain124") is False


@pytest.mark.intermediate
class TestVerifyPasswordEdgeCases:
    def test_same_password_hashes_differently(self):
        assert hasher.hash("same") != hasher.hash("same")

    def test_corrupted_hash_returns_false(self):
        assert verify_password("$argon2id$garbage", "x") is False

    def test_password_is_case_sensitive(self, stored_hash):
        assert verify_password(stored_hash, "S3CRET") is False

    def test_unicode_password_round_trips(self):
        assert verify_password(hasher.hash("pässwörd✨"), "pässwörd✨") is True

    def test_unicode_legacy_password(self):
        assert verify_password("pässwörd", "pässwörd") is True


@pytest.mark.intermediate
class TestAddUser:
    def test_add_user_returns_new_id(self, db):
        db.responses = [[(55,)]]

        assert user("bob", "pw").addUser() == 55

    def test_add_user_stores_hash_not_password(self, db):
        db.responses = [[(55,)]]

        user("bob", "pw").addUser()

        username, stored = db.calls[0][1]
        assert (username, stored.startswith("$argon2"), verify_password(stored, "pw")) == ("bob", True, True)

    def test_duplicate_username_raises_value_error(self, db):
        db.responses = [errors.UniqueViolation("duplicate")]

        with pytest.raises(ValueError, match="ALREADY TAKEN"):
            user("bob", "pw").addUser()

    def test_duplicate_username_rolls_back(self, db):
        db.responses = [errors.UniqueViolation("duplicate")]

        with pytest.raises(ValueError):
            user("bob", "pw").addUser()

        assert db.rollbacks == 1


@pytest.mark.intermediate
class TestCheckValidity:
    def test_unknown_user_is_rejected(self, db):
        db.responses = [[]]

        with pytest.raises(ValueError, match="INVALID USERNAME OR PASSWORD"):
            user("ghost", "pw").checkValidity()

    def test_wrong_password_is_rejected(self, db, stored_hash):
        db.responses = [[(7, stored_hash)]]

        with pytest.raises(ValueError, match="INVALID USERNAME OR PASSWORD"):
            user("bob", "wrong").checkValidity()

    def test_correct_password_sets_id(self, db, stored_hash):
        db.responses = [[(7, stored_hash)]]
        account = user("bob", "s3cret")

        assert (account.checkValidity(), account._id) == (True, 7)

    def test_current_hash_is_not_rewritten(self, db, stored_hash):
        db.responses = [[(7, stored_hash)]]

        user("bob", "s3cret").checkValidity()

        assert len(db.calls) == 1


@pytest.mark.advanced
class TestPasswordUpgrade:
    def test_plaintext_password_is_upgraded_on_login(self, db):
        db.responses = [[(7, "plain123")], []]

        user("bob", "plain123").checkValidity()

        sql, (new_hash, user_id) = db.sql(1), db.calls[1][1]
        assert "UPDATE users SET password" in sql
        assert (user_id, verify_password(new_hash, "plain123")) == (7, True)

    def test_failed_plaintext_login_is_not_upgraded(self, db):
        db.responses = [[(7, "plain123")]]

        with pytest.raises(ValueError):
            user("bob", "wrong").checkValidity()

        assert len(db.calls) == 1

    def test_outdated_hash_is_rehashed(self, db):
        from argon2 import PasswordHasher

        weak = PasswordHasher(time_cost=1, memory_cost=8192).hash("pw")
        db.responses = [[(7, weak)], []]

        user("bob", "pw").checkValidity()

        assert "UPDATE users SET password" in db.sql(1)


@pytest.mark.intermediate
class TestFetchAndDelete:
    def test_fetch_review_prints_rows(self, db, capsys):
        account = user("bob", "pw")
        account._id = 7
        db.responses = [[("inception", 5, "great")]]

        assert account.fetchReview() == [("inception", 5, "great")]
        assert "NAME: inception | RATING: 5 | COMMENT: great" in capsys.readouterr().out

    def test_fetch_review_empty(self, db, capsys):
        account = user("bob", "pw")
        account._id = 7

        assert account.fetchReview() == []
        assert "NO REVIEWS FOUND" in capsys.readouterr().out

    def test_delete_user_not_found_raises(self, db, stored_hash):
        db.responses = [[(7, stored_hash)], [], []]

        with pytest.raises(ValueError, match="USER NOT FOUND"):
            user("bob", "s3cret").deleteUser()
