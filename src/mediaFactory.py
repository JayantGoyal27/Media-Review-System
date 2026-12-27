# from db import connection as conn
from db import pool
import psycopg
import asyncio
import csv
import selectors
from customlogging import logger

async def setFavorite(userid,mid):
    async with pool.connection() as conn:
        cur=await conn.execute("SELECT id FROM favorite WHERE userid=%s and mediaid=%s",(userid,mid))
        if await cur.fetchone() is not None:
            print("ALREADY IN YOU FAVORITE")
        else:
            await conn.execute(
                """
                INSERT INTO favorite (userid,mediaid)
                VALUES (%s,%s)
                """,
                (userid,mid)
            )
            print(f"{mid} : ADDED IN YOUR FAVORITE")

async def deleteFavorite(userid, mid):
    async with pool.connection() as conn:
        cur = await conn.execute(
            """
            DELETE FROM favorite
            WHERE userid=%s AND mediaid=%s
            RETURNING id
            """,
            (userid, mid)
        )
        if await cur.fetchone() is None:
            print("ALREADY NOT IN YOUR FAVORITES")
        else:
            print(f"{mid} : REMOVED FROM YOUR FAVORITES")

async def listFavorite(userid):
    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT mediaid FROM favorite WHERE userid=%s",
            (userid,)
        )

        rows = await cur.fetchall()
        mediaids = [row[0] for row in rows]

    if not mediaids:
        print("NO FAVORITES FOUND")
        return

    for media_type in ("movies", "songs", "webshows"):
        await fetchmedia(media_type, mediaids)
    

async def setMedia(name, media_type, genre):

    async with pool.connection() as conn:

        cur = await conn.execute(
            """
            INSERT INTO media (name, type, genre)
            VALUES (%s, %s, %s)
            ON CONFLICT (name, type) DO NOTHING
            RETURNING id
            """,
            (name, media_type, genre)
        )

        result = await cur.fetchone()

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

async def deleteMedia(name,type,genre):
    async with pool.connection() as conn:
        cur= await conn.execute("DELETE FROM media WHERE name=%s AND type=%s AND genre=%s RETURNING id",(name.lower(),type.lower(),genre.lower()))
        media_id=(await cur.fetchone())[0]
        print(media_id)
        logger.info(f"MEDIA DELETED | id={media_id} | name={name} | genre={genre}")

async def fetchmedia(type,mediaid=None):
    async with pool.connection() as conn:
        print(f"{type.upper()}:")
        if mediaid is not None:
            cur = await conn.execute(t"SELECT * FROM {type:i} WHERE id = ANY({mediaid})")
        else:
            cur = await conn.execute(t"SELECT * FROM {type:i}")
        media=await cur.fetchall()
        for mid, name, rating, genre in media:
            if rating is not None:
                print(f"ID: {mid} | Name: {name:<20} | Rating: {rating:.2f} | Genre: {genre}")
            else:
                print(f"ID: {mid} | Name: {name:<20} | Rating: {rating } | Genre: {genre}")
        logger.info(f"FETCHED {len(media)} ENTRIES FROM {type}")
    
class MediaFactory:

    @staticmethod
    async def createMedia(name, type, genre):
        try:
            return await setMedia(name.lower(),type.lower(),genre.lower())
        except KeyError:
            logger.error(f"INVALID MEDIA TYPE: {genre}")
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {genre}")
        
    @staticmethod
    async def bulkMediaCreation(file):
        task=[]
        with open(file,"r") as f:
            reader=csv.reader(f)
            for rowNumber,row in enumerate(reader,start=1):
                if not row:
                    continue
                try:
                    name,type,genre=row
                    task.append(
                        MediaFactory.createMedia(name,type,genre)
                    )
                except ValueError:
                    logger.error(f"INVALID ROW {rowNumber} IN {file}: {row}")
                    raise ValueError("this is a value error")

        logger.info(f"BULK MEDIA: {len(task)} ENTRIES QUEUED FROM {file}")
        await asyncio.gather(*task)

    @staticmethod
    async def deleteMedia(name, type,genre):
        try:
            return await deleteMedia(name,type,genre)
        except KeyError:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")

    @staticmethod
    async def lists():
        medias=["movies","songs","webshows"]
        for media in medias:
            await fetchmedia(media)

    @staticmethod
    async def medialist(type):
        await fetchmedia(type)

    @staticmethod
    async def favorite(userid):
        await listFavorite(userid)
    @staticmethod
    async def addfavorite(userid,mid):
        await setFavorite(userid,mid)

    @staticmethod
    async def removefavorite(userid,mid):
        await deleteFavorite(userid,mid)

# async def main():
#     async with pool:

#         # await MediaFactory.bulkMediaCreation("media.txt")
#         # await MediaFactory.deleteMedia("bhaagi","movie")
#         # await MediaFactory.deleteMedia("end of the world","songs")
#         # await MediaFactory.deleteMedia("house of cards","shows")
#         # await MediaFactory.lists()
#         await MediaFactory.medialist("songs")

# asyncio.run(
#     main(),
#     loop_factory=lambda: asyncio.SelectorEventLoop(
#         selectors.SelectSelector()
#     )
# )


# media = MediaFactory.createMedia("saiyaara", "movie")
# delmedia=MediaFactory.deleteMedia("saiyaara","movie")
# MediaFactory.lists()
