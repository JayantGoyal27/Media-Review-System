# from db import connection as conn
from db import pool
import asyncio
import csv
import selectors
import random
from customlogging import logger
async def InsertReview(uid,mid,rating,comments):
    
    async with pool.connection() as conn:
        # await randomtime()
        await conn.execute(
            t"INSERT INTO reviews (userid,mediaid,ratings,comments) VALUES ({uid},{mid},{rating},{comments})"
        )
        print(f"inserted {comments}")
        logger.info(f"REVIEW ADDED | uid={uid} | mid={mid} | rating={rating}")
        
# async def randomtime():
#     t=random.uniform(0,3)
#     print(f"it will take {t} time")
#     await asyncio.sleep(t)

async def fetch_reviews(media: str, k: int | None = None):
    query = """
        SELECT m.name,r.ratings, r.comments
        FROM reviews r
        JOIN media m ON m.id = r.mediaid
        WHERE m.name = %s
        ORDER BY r.ratings DESC
        LIMIT %s
    """
    if k is not None and k < 0:
        logger.error(f"INVALID k={k} FOR {media}")
        raise ValueError("k must be non-negative")
    
    async with pool.connection() as conn:
        cur = await conn.execute(query, (media, k))
        results= await cur.fetchall()
        logger.info(f"FETCHED {len(results)} REVIEWS FOR {media} (k={k})")
        if not results:
            logger.warning(f"NO REVIEWS FOUND FOR {media}")
        for name,rating, comment in results:
            print(f"NAME: {name} | Rating: {rating} | Comment: {comment}")
        # for rating, comment in results:
        #     print(f"Rating: {rating} | Comment: {comment}")

class reviewFactory:

    @staticmethod
    async def addReview(uid, mid, rating, comments):
        await InsertReview(uid, mid, rating, comments)

    @staticmethod
    async def bulk_review(file):
        tasks = []
        with open(file, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            for row_number, row in enumerate(reader, start=1):
                if not row:
                    continue
                try:
                    uid, mid, rating, comment = row
                    uid = int(uid)
                    mid = int(mid)
                    rating = int(rating)
                    if not 0 <= rating <= 5:
                        raise ValueError("Rating must be between 0 and 5")
                    tasks.append(
                        reviewFactory.addReview(
                            uid, mid, rating, comment
                        )
                    )
                except ValueError as e:
                    logger.warning(f"INVALID ROW {row_number} IN {file}: {e}")
                    print(f"Invalid data at row {row_number}: {e}")
        logger.info(f"BULK REVIEWS: {len(tasks)} VALID ENTRIES QUEUED FROM {file}")
        await asyncio.gather(*tasks)

    # async def bulk_review(file):
    #     with open(file, "r", encoding="utf-8", newline="") as f:
    #         reader = csv.reader(f)
    #         for row_number, row in enumerate(reader, start=1):
    #             if not row:
    #                 continue
    #             try:
    #                 uid, mid, rating, comment = row
    #                 uid = int(uid)
    #                 mid = int(mid)
    #                 rating = int(rating)
    #                 if not 0 <= rating <= 5:
    #                     raise ValueError("RATING MUST BE BETWEEN 0-5")
    #                 await reviewFactory.addReview(uid, mid, rating, comment)
    #             except ValueError as e:
    #                 print(f"Invalid data at row {row_number}: {e}")
    
    @staticmethod
    async def topK(media, k=None):
        return await fetch_reviews(media, k)

    @staticmethod
    def getRecomendation():
        pass

# async def main():
#     async with pool:
#         await reviewFactory.bulk_review("reviews.txt")
#         # reviews = await fetch_reviews("suits")
#         results = await asyncio.gather(
#             fetch_reviews("saiyaara"),
#             fetch_reviews("skyfall")
#         )
#         for reviews in results:
#             for name,rating, comment in reviews:
#                 print(f"NAME: {name} | Rating: {rating} | Comment: {comment}")
#         # for rating, comment in results:
#         #     print(f"Rating: {rating} | Comment: {comment}")


# asyncio.run(
#     main(),
#     loop_factory=lambda: asyncio.SelectorEventLoop(
#         selectors.SelectSelector()
#     )
# )

# a=reviewFactory.addReview(1111,11111,5,"good")
# 
# asyncio.run(reviewFactory.topK("saiyaara"))
# bulk=reviewFactory.bulk_review(file=r"src\reviews.txt")

# async def main():
#     async with pool:
#         reviews = await reviewFactory.topK("saiyaara")
#         print(reviews)


# if __name__ == "__main__":
#     asyncio.run(main())