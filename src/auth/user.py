from src.db.db import connection as conn
from psycopg import errors
from src.customlogging import logger
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
import secrets

hasher = PasswordHasher()


def verify_password(stored_password, password):
    if stored_password.startswith("$argon2"):
        try:
            return hasher.verify(stored_password, password)
        except (VerificationError, InvalidHashError):
            return False

    # Legacy plaintext row from before hashing was added.
    return secrets.compare_digest(stored_password.encode(), password.encode())


class user:

    def __init__(self, username, password):
        self._username = username
        self._password = password
        self._id = None

    # REGISTER USER
    def addUser(self):

        with conn.transaction():

            try:
                cur = conn.execute(
                    """
                    INSERT INTO users (username, password)
                    VALUES (%s, %s)
                    RETURNING id
                    """,
                    (self._username, hasher.hash(self._password))
                )

                self._id = (cur.fetchone())[0]
                logger.info("USER CREATED | user_id=%s", self._id)

            except errors.UniqueViolation:
                logger.warning("USER CREATION REJECTED | duplicate username")
                raise ValueError(
                    "PLEASE CHOOSE A DIFFERENT USERNAME | ALREADY TAKEN"
                )

        return self._id

    # VALIDATE USER LOGIN
    def checkValidity(self):

        with conn.transaction():

            cur = conn.execute(
                """
                SELECT id, password
                FROM users
                WHERE username = %s
                """,
                (self._username,)
            )

            result = cur.fetchone()

            if result is None:
                logger.warning("LOGIN REJECTED | invalid credentials")
                raise ValueError(
                    "INVALID USERNAME OR PASSWORD"
                )

            self._id, stored_password = result

            if not verify_password(stored_password, self._password):
                logger.warning("LOGIN REJECTED | invalid credentials")
                raise ValueError(
                    "INVALID USERNAME OR PASSWORD"
                )

            # Upgrade old plaintext passwords (or outdated hashes) on successful login.
            if not stored_password.startswith("$argon2") or hasher.check_needs_rehash(stored_password):
                conn.execute(
                    "UPDATE users SET password = %s WHERE id = %s",
                    (hasher.hash(self._password), self._id)
                )
                logger.info("PASSWORD HASH UPGRADED | user_id=%s", self._id)

            return True

    # FETCH USER REVIEWS
    def fetchReview(self):

        if self._id is None:
            self.checkValidity()

        with conn.transaction():

            cur = conn.execute(
                """
                SELECT
                    m.name AS medianame,
                    r.ratings AS ratings,
                    r.comments AS comments
                FROM reviews AS r
                JOIN media AS m
                    ON r.mediaid = m.id
                WHERE r.userid = %s
                """,
                (self._id,)
            )

            reviews = cur.fetchall()

        logger.info(
            "USER REVIEWS FETCHED | user_id=%s | count=%s",
            self._id,
            len(reviews)
        )

        if not reviews:
            print("NO REVIEWS FOUND")
            return []

        for media_name, rating, comment in reviews:
            print(
                f"NAME: {media_name} | "
                f"RATING: {rating} | "
                f"COMMENT: {comment}"
            )

        return reviews

    # DELETE USER
    def deleteUser(self):

        self.checkValidity()

        with conn.transaction():

            # Delete reviews belonging to the user first
            conn.execute(
                """
                DELETE FROM reviews
                WHERE userid = %s
                """,
                (self._id,)
            )

            # Delete user account
            cur = conn.execute(
                """
                DELETE FROM users
                WHERE id = %s
                RETURNING id
                """,
                (self._id,)
            )

            deleted_user = cur.fetchone()

        if deleted_user is None:
            raise ValueError("USER NOT FOUND")

        logger.info("USER DELETED | user_id=%s", self._id)
        print("USER DELETED SUCCESSFULLY")

        return True
