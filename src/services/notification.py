from src.db.db import connection as conn
from src.customlogging import logger


def get_notifications(userid, mediaid):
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

    with conn.transaction():
        cur = conn.execute(query, (userid, mediaid, userid))
        notifications = cur.fetchall()

    logger.info(
        "NOTIFICATIONS FETCHED | user_id=%s | media_id=%s | count=%s",
        userid,
        mediaid,
        len(notifications)
    )
    return notifications


def mark_as_read(userid, notification_ids):
    query = """
        INSERT INTO notification_reads (userid, notification_id)
        VALUES (%s, %s)
        ON CONFLICT DO NOTHING;
    """

    with conn.transaction():
        with conn.cursor() as cur:
            cur.executemany(
                query,
                [(userid, nid) for nid in notification_ids]
            )

    logger.info(
        "NOTIFICATIONS MARKED READ | user_id=%s | count=%s",
        userid,
        len(notification_ids)
    )


def fetchNotification(userid, mediaid):
    notifications = get_notifications(userid, mediaid)

    if notifications:
        for nid, name, rating, comment in notifications:
            print(f"\nMedia: {name}")
            print(f"Rating: {rating}/5")
            print(f"Comment: {comment}")

        mark_as_read(
            userid,
            [row[0] for row in notifications]
        )
    else:
        print("No notifications found for this favorite media.")