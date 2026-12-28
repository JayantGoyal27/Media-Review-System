from db import pool
from psycopg import errors
from customlogging import logger


class user:

    def __init__(self, username, password):
        self._username = username
        self._password = password
        self._id = None

    # REGISTER USER
    async def addUser(self):

        async with pool.connection() as conn:

            try:
                cur = await conn.execute(
                    """
                    INSERT INTO users (username, password)
                    VALUES (%s, %s)
                    RETURNING id
                    """,
                    (self._username, self._password)
                )

                self._id = (await cur.fetchone())[0]
                logger.info("USER CREATED | user_id=%s", self._id)

            except errors.UniqueViolation:
                logger.warning("USER CREATION REJECTED | duplicate username")
                raise ValueError(
                    "PLEASE CHOOSE A DIFFERENT USERNAME | ALREADY TAKEN"
                )

        return self._id

    # VALIDATE USER LOGIN
    async def checkValidity(self):

        async with pool.connection() as conn:

            cur = await conn.execute(
                """
                SELECT id, password
                FROM users
                WHERE username = %s
                """,
                (self._username,)
            )

            result = await cur.fetchone()

            if result is None:
                logger.warning("LOGIN REJECTED | invalid credentials")
                raise ValueError(
                    "INVALID USERNAME OR PASSWORD"
                )

            self._id, stored_password = result

            if stored_password != self._password:
                logger.warning("LOGIN REJECTED | invalid credentials")
                raise ValueError(
                    "INVALID USERNAME OR PASSWORD"
                )

            return True

    # FETCH USER REVIEWS
    async def fetchReview(self):

        if self._id is None:
            await self.checkValidity()

        async with pool.connection() as conn:

            cur = await conn.execute(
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

            reviews = await cur.fetchall()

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
    async def deleteUser(self):

        await self.checkValidity()

        async with pool.connection() as conn:

            # Delete reviews belonging to the user first
            await conn.execute(
                """
                DELETE FROM reviews
                WHERE userid = %s
                """,
                (self._id,)
            )

            # Delete user account
            cur = await conn.execute(
                """
                DELETE FROM users
                WHERE id = %s
                RETURNING id
                """,
                (self._id,)
            )

            deleted_user = await cur.fetchone()

        if deleted_user is None:
            raise ValueError("USER NOT FOUND")

        logger.info("USER DELETED | user_id=%s", self._id)
        print("USER DELETED SUCCESSFULLY")

        return True
