import redis.asyncio as redis
from customlogging import logger
redis_client = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True
)

CACHE_TTL = 300

async def invalidate_reviews_cache(media_name: str):
    pattern = f"reviews:{media_name.lower()}:*"

    try:
        keys = []

        async for key in redis_client.scan_iter(match=pattern):
            keys.append(key)

        if keys:
            await redis_client.delete(*keys)

        logger.info(
            f"INVALIDATED {len(keys)} CACHE ENTRIES FOR {media_name}"
        )

    except redis.RedisError:
        logger.exception(
            f"FAILED TO INVALIDATE CACHE FOR {media_name}"
        )