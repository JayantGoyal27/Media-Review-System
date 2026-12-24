from customlogging import logger


async def insert_review(conn, uid, mid, rating, comments):
    """
    Insert one review using an existing database connection.

    Returns the media name for Redis invalidation.

    Transaction management belongs to the caller.
    """

    if not 0 <= rating <= 5:
        raise ValueError("Rating must be between 0 and 5")

    # Check whether the media exists
    cur = await conn.execute(
        """
        SELECT name
        FROM media
        WHERE id = %s
        """,
        (mid,)
    )

    media = await cur.fetchone()

    if media is None:
        raise ValueError(f"MEDIA ID DOES NOT EXIST: {mid}")

    media_name = media[0]

    # Insert review
    await conn.execute(
        """
        INSERT INTO reviews
        (userid, mediaid, ratings, comments)
        VALUES (%s, %s, %s, %s)
        """,
        (uid, mid, rating, comments)
    )

    logger.info(
        f"REVIEW INSERTED | "
        f"user={uid} | media={mid} | rating={rating}"
    )

    return media_name