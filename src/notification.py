import asyncio
from db import pool
from customlogging import logger

async def get_notifications(userid, mediaid):
    query = """
        SELECT n.id, m.name, r.ratings, r.comments
        FROM notifications n
        JOIN reviews r ON r.id = n.review_id
        JOIN media m ON m.id = n.mediaid
        JOIN favorite f ON f.mediaid = n.mediaid
        WHERE f.userid = %s
          AND n.mediaid = %s
          AND NOT EXISTS (
              SELECT 1
              FROM notification_reads nr
              WHERE nr.userid = %s
                AND nr.notification_id = n.id
          )
        ORDER BY n.created_at ASC, n.id ASC;
    """

    async with pool.connection() as conn:
        cur = await conn.execute(
            query, (userid, mediaid, userid)
        )
        notifications = await cur.fetchall()
        logger.info(
            "NOTIFICATIONS FETCHED | user_id=%s | media_id=%s | count=%s",
            userid,
            mediaid,
            len(notifications)
        )
        return notifications

async def mark_as_read(userid, notification_ids):
    query = """
        INSERT INTO notification_reads (userid, notification_id)
        VALUES (%s, %s)
        ON CONFLICT DO NOTHING;
    """

    async with pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.executemany(
                query,
                [(userid, nid) for nid in notification_ids]
            )
    logger.info(
        "NOTIFICATIONS MARKED READ | user_id=%s | count=%s",
        userid,
        len(notification_ids)
    )


async def fetchNotification(userid,mediaid):
    notifications = await get_notifications(userid,mediaid)

    if notifications:
        for nid, name, rating, comment in notifications:
            print(f"\nMedia: {name}")
            print(f"Rating: {rating}/5")
            print(f"Comment: {comment}")

        await mark_as_read(
            userid,
            [row[0] for row in notifications]
        )
    else:
        print("No notifications found for this favorite media.")