from customlogging import logger


async def insert_review(conn, uid, mid, rating, comments):

    if not 0 <= rating <= 5:
        raise ValueError("Rating must be between 0 and 5")

    cur = await conn.execute("SELECT name FROM media WHERE id = %s",(mid,))
    media = await cur.fetchone()

    if media is None:
        raise ValueError(f"MEDIA ID DOES NOT EXIST: {mid}")

    media_name = media[0]

    review = await conn.execute(t"SELECT id FROM reviews WHERE userid = {uid} AND mediaid = {mid}")
    reviewid = await review.fetchone()

    if reviewid is not None:

        await conn.execute("UPDATE reviews SET ratings = %s,comments = %s WHERE id = %s", (rating, comments, reviewid[0]))
        logger.info(f"REVIEW UPDATED | user={uid} | media={mid} | rating={rating}")

    else:
        await conn.execute(
            """
            INSERT INTO reviews
            (userid, mediaid, ratings, comments)
            VALUES (%s, %s, %s, %s)
            """,
            (uid, mid, rating, comments)
        )
        logger.info(f"REVIEW INSERTED | user={uid} | media={mid} | rating={rating}")
    return media_name