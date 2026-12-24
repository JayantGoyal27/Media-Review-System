import asyncio
import json

import redis.exceptions

from customlogging import logger
from db import pool

from review_repository import insert_review
from threading_reviews import submit_reviews_threaded

from redis_cache import (
    redis_client,
    CACHE_TTL,
    invalidate_reviews_cache
)


class reviewFactory:

    @staticmethod
    async def addReview(uid, mid, rating, comments):
        """
        Insert a single review and invalidate its cache.
        """

        async with pool.connection() as conn:

            media_name = await insert_review(
                conn,
                uid,
                mid,
                rating,
                comments
            )

        # Database transaction has committed.
        await invalidate_reviews_cache(media_name)

        logger.info(
            f"SINGLE REVIEW COMPLETED | "
            f"user={uid} | media={mid}"
        )

        print(f"Inserted review: {comments}")


    @staticmethod
    async def bulk_review(file, workers=4):
        """
        Import reviews using multiple threads.

        Redis invalidation runs on the main event loop.
        """

        logger.info(
            f"STARTING BULK REVIEW | "
            f"file={file} | workers={workers}"
        )

        # Execute the blocking threaded importer
        # without blocking the main event loop.
        count, affected_media = await asyncio.to_thread(submit_reviews_threaded,file,workers)

        if count == 0:
            print("No reviews found in CSV")
            return

        # Invalidate each affected media cache once.
        for media_name in affected_media:

            await invalidate_reviews_cache(media_name)

            logger.info(
                f"CACHE INVALIDATED | media={media_name}"
            )

        logger.info(
            f"BULK REVIEW COMPLETED | "
            f"reviews={count} | "
            f"affected_media={len(affected_media)}"
        )

        print(
            f"Successfully processed {count} reviews "
            f"using {workers} workers"
        )


    @staticmethod
    async def fetch_reviews(media: str, k: int | None = None):

        if k is not None and k < 0:
            raise ValueError("k must be non-negative")

        cache_key = f"reviews:{media.lower()}:{k}"

        results = None

        try:
            cached_data = await redis_client.get(cache_key)

            if cached_data is not None:

                logger.info(f"CACHE HIT FOR {media}")

                print("CACHE HIT: Fetching from Redis")

                results = json.loads(cached_data)

        except redis.exceptions.RedisError as e:
            logger.warning(f"REDIS ERROR: {e}")

        if results is None:

            print("CACHE MISS: Fetching from PostgreSQL")

            query = """
                SELECT m.name, r.ratings, r.comments
                FROM reviews r
                JOIN media m ON m.id = r.mediaid
                WHERE m.name = %s
                ORDER BY r.ratings DESC
                LIMIT %s
            """

            async with pool.connection() as conn:

                cur = await conn.execute(
                    query,
                    (media, k)
                )

                results = await cur.fetchall()

                logger.info(
                    f"FETCHED {len(results)} REVIEWS "
                    f"FOR {media} (k={k})"
                )

            try:
                await redis_client.set(
                    cache_key,
                    json.dumps(results),
                    ex=CACHE_TTL
                )

                logger.info(
                    f"CACHED REVIEWS FOR {media}"
                )

            except redis.exceptions.RedisError as e:
                logger.warning(
                    f"REDIS CACHE WRITE FAILED: {e}"
                )

        if not results:

            logger.warning(
                f"NO REVIEWS FOUND FOR {media}"
            )

            print(f"No reviews found for {media}")
            return

        for name, rating, comment in results:

            print(
                f"NAME: {name} | "
                f"Rating: {rating} | "
                f"Comment: {comment}"
            )