from db import pool, connection as conn
import asyncio
import csv
from customlogging import logger

INSERT_MEDIA_QUERY = """
    INSERT INTO media (name, type, genre)
    VALUES (%s, %s, %s)
    ON CONFLICT (name, type) DO NOTHING
    RETURNING id
"""


def setFavorite(userid, mid):
    with conn.transaction():
        cur = conn.execute("SELECT id FROM favorite WHERE userid=%s and mediaid=%s", (userid, mid))
        if cur.fetchone() is not None:
            print("ALREADY IN YOU FAVORITE")
        else:
            conn.execute(
                """
                INSERT INTO favorite (userid,mediaid)
                VALUES (%s,%s)
                """,
                (userid, mid)
            )
            logger.info("FAVORITE ADDED | user_id=%s | media_id=%s", userid, mid)
            print(f"{mid} : ADDED IN YOUR FAVORITE")


def deleteFavorite(userid, mid):
    with conn.transaction():
        cur = conn.execute(
            """
            DELETE FROM favorite
            WHERE userid=%s AND mediaid=%s
            RETURNING id
            """,
            (userid, mid)
        )
        if cur.fetchone() is None:
            print("ALREADY NOT IN YOUR FAVORITES")
        else:
            logger.info("FAVORITE REMOVED | user_id=%s | media_id=%s", userid, mid)
            print(f"{mid} : REMOVED FROM YOUR FAVORITES")


def listFavorite(userid):
    with conn.transaction():
        cur = conn.execute(
            "SELECT mediaid FROM favorite WHERE userid=%s",
            (userid,)
        )
        mediaids = [row[0] for row in cur.fetchall()]

    logger.info("FAVORITES FETCHED | user_id=%s | count=%s", userid, len(mediaids))

    if not mediaids:
        print("NO FAVORITES FOUND")
        return

    for media_type in ("movies", "songs", "webshows"):
        fetchmedia(media_type, mediaids)


def reportMediaResult(result, name, media_type, genre):
    if result is None:
        logger.warning(
            f"MEDIA ALREADY EXISTS | name={name} | type={media_type}"
        )
        print("MEDIA ALREADY EXISTS")
        return

    media_id = result[0]

    logger.info(
        f"MEDIA CREATED | id={media_id} | "
        f"name={name} | type={media_type} | genre={genre}"
    )

    print(f"MEDIA CREATED : ID : {media_id}")


def setMedia(name, media_type, genre):
    with conn.transaction():
        cur = conn.execute(INSERT_MEDIA_QUERY, (name.lower(), media_type, genre))
        result = cur.fetchone()

    reportMediaResult(result, name, media_type, genre)


# Async variant used only by bulk import, so rows are inserted concurrently.
async def setMediaAsync(name, media_type, genre):
    async with pool.connection() as aconn:
        cur = await aconn.execute(INSERT_MEDIA_QUERY, (name.lower(), media_type, genre))
        result = await cur.fetchone()

    reportMediaResult(result, name, media_type, genre)


def deleteMedia(name, type, genre):
    with conn.transaction():
        cur = conn.execute("DELETE FROM media WHERE name=%s AND type=%s AND genre=%s RETURNING id", (name.lower(), type.lower(), genre.lower()))
        media_id = cur.fetchone()[0]
        print(media_id)
        logger.info(f"MEDIA DELETED | id={media_id} | name={name} | genre={genre}")


def fetchmedia(type, mediaid=None):
    with conn.transaction():
        print(f"{type.upper()}:")
        if mediaid is not None:
            cur = conn.execute(t"SELECT * FROM {type:i} WHERE id = ANY({mediaid})")
        else:
            cur = conn.execute(t"SELECT * FROM {type:i}")
        media = cur.fetchall()
        for mid, name, rating, genre in media:
            if rating is not None:
                print(f"ID: {mid} | Name: {name:<20} | Rating: {rating:.2f} | Genre: {genre}")
            else:
                print(f"ID: {mid} | Name: {name:<20} | Rating: {rating } | Genre: {genre}")
        logger.info(f"FETCHED {len(media)} ENTRIES FROM {type}")


class MediaFactory:

    @staticmethod
    def createMedia(name, type, genre):
        try:
            return setMedia(name.lower(), type.lower(), genre.lower())
        except KeyError:
            logger.error(f"INVALID MEDIA TYPE: {genre}")
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {genre}")

    @staticmethod
    async def bulkMediaCreation(file):
        task = []
        with open(file, "r") as f:
            reader = csv.reader(f)
            for rowNumber, row in enumerate(reader, start=1):
                if not row:
                    continue
                try:
                    name, type, genre = row
                    task.append(
                        setMediaAsync(name.lower(), type.lower(), genre.lower())
                    )
                except ValueError:
                    logger.error(f"INVALID ROW {rowNumber} IN {file}: {row}")
                    raise ValueError("this is a value error")

        logger.info(f"BULK MEDIA: {len(task)} ENTRIES QUEUED FROM {file}")
        await asyncio.gather(*task)
        logger.info("BULK MEDIA IMPORT COMPLETED | count=%s", len(task))

    @staticmethod
    def deleteMedia(name, type, genre):
        try:
            return deleteMedia(name, type, genre)
        except KeyError:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")

    @staticmethod
    def lists():
        medias = ["movies", "songs", "webshows"]
        for media in medias:
            fetchmedia(media)

    @staticmethod
    def medialist(type):
        fetchmedia(type)

    @staticmethod
    def favorite(userid):
        listFavorite(userid)

    @staticmethod
    def addfavorite(userid, mid):
        setFavorite(userid, mid)

    @staticmethod
    def removefavorite(userid, mid):
        deleteFavorite(userid, mid)