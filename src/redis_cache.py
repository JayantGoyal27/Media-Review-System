import redis.asyncio as redis

from customlogging import logger

CACHE_TTL = 180
CACHE_TTL_JITTER =60

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)


async def invalidate_reviews_cache(media_name):
    """
    Invalidate all cached review queries
    for the given media name.
    """

    pattern = f"reviews:{media_name.lower()}:*"

    try:
        keys = []

        async for key in redis_client.scan_iter(
            match=pattern
        ):
            keys.append(key)

        if keys:
            await redis_client.delete(*keys)

            logger.info(
                f"INVALIDATED {len(keys)} CACHE KEYS "
                f"FOR {media_name}"
            )

    except redis.RedisError as e:
        logger.warning(
            f"CACHE INVALIDATION FAILED | "
            f"media={media_name} | error={e}"
        )