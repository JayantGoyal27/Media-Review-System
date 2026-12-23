# from db import connection as conn
from db import pool
import psycopg
import asyncio
import csv
import selectors
from customlogging import logger

async def avialablityCheck(name,type):
    async with pool.connection() as conn:
        cur =await conn.execute(t"SELECT id FROM media WHERE name={name} AND type={type}")
        return (await cur.fetchall())[0]
        
        
async def setMedia(name,type,genre):
    id =await avialablityCheck(name,type)
    if id is not None:
        print(f"THIS MEDIA IS ALREADY IN THE DATABASE : ID : {id[0]}")
    else:
        try:
            async with pool.connection() as conn:
                cur= await conn.execute("INSERT INTO media(name,type,genre) values (%s,%s,%s) RETURNING id",(name,type,genre))
                media_id = (await cur.fetchone())[0]
                print(media_id)
            logger.info(f"MEDIA CREATED | id={media_id} | name={name} | genre={genre}")
        except psycopg.errors.UniqueViolation:
            logger.warning(f"MEDIA ALREADY EXISTS | name={name} | genre={genre}")
            print("media already contain this value")



async def deleteMedia(name,type,genre):
    async with pool.connection() as conn:
        cur= await conn.execute("DELETE FROM media WHERE name=%s AND type=%s AND genre=%s RETURNING id",(name.lower(),type.lower(),genre.lower()))
        media_id=(await cur.fetchone())[0]
        print(media_id)
        logger.info(f"MEDIA DELETED | id={media_id} | name={name} | genre={genre}")

async def fetchmedia(type):
    async with pool.connection() as conn:
        print(f"{type.upper()}:")
        cur = await conn.execute(t"SELECT * FROM {type:i}")
        media=await cur.fetchall()
        for mid, name, rating, genre in media:
            if rating is not None:
                print(f"ID: {mid} | Name: {name} | Rating: {rating:.2f} | Genre: {genre}")
            else:
                print(f"ID: {mid} | Name: {name} | Rating: {rating } | Genre: {genre}")
        logger.info(f"FETCHED {len(media)} ENTRIES FROM {genre}")
    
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
