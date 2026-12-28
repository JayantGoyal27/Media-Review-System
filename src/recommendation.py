from db import pool
from customlogging import logger


async def recommend_by_genre(userid: int, k: int = 10):

    query = """
        WITH user_preferences AS (
            SELECT
                m.genre,
                AVG(r.ratings) AS preference_score
            FROM reviews r
            JOIN media m
                ON m.id = r.mediaid
            WHERE r.userid = %s
              AND m.genre IS NOT NULL
            GROUP BY m.genre
        ),

        media_ratings AS (
            SELECT
                m.id,
                m.name,
                m.type,
                m.genre,
                AVG(r.ratings) AS average_rating,
                COUNT(r.id) AS review_count
            FROM media m
            LEFT JOIN reviews r
                ON m.id = r.mediaid
            GROUP BY
                m.id, m.name, m.type, m.genre
        ),

        ranked_recommendations AS (
            SELECT
                mr.id,
                mr.name,
                mr.type,
                mr.genre,
                ROUND(mr.average_rating, 2) AS rating,
                ROUND(up.preference_score, 2) AS preference,

                ROW_NUMBER() OVER (
                    PARTITION BY mr.type
                    ORDER BY
                        up.preference_score DESC NULLS LAST,
                        mr.average_rating DESC NULLS LAST,
                        mr.review_count DESC,
                        mr.id
                ) AS rn

            FROM media_ratings mr

            LEFT JOIN user_preferences up
                ON mr.genre = up.genre

            WHERE NOT EXISTS (
                SELECT 1
                FROM reviews r
                WHERE r.userid = %s
                  AND r.mediaid = mr.id
            )
        )

        SELECT
            id,
            name,
            type,
            genre,
            rating,
            preference

        FROM ranked_recommendations

        WHERE rn <= %s

        ORDER BY
            CASE
                WHEN type = 'movie' THEN 1
                WHEN type = 'song' THEN 2
                WHEN type = 'show' THEN 3
                ELSE 4
            END,
            rn
    """

    async with pool.connection() as conn:
        cur = await conn.execute(
            query,
            (userid, userid, k)
        )

        recommendations = await cur.fetchall()
        logger.info(
            "RECOMMENDATIONS FETCHED | user_id=%s | requested_per_type=%s | count=%s",
            userid,
            k,
            len(recommendations)
        )
        return recommendations


async def show_recommendations(userid: int, k: int = 10):

    recommendations = await recommend_by_genre(userid, k)

    if not recommendations:
        logger.info("NO RECOMMENDATIONS AVAILABLE | user_id=%s", userid)
        print("No recommendations available.")
        return

    categories = {
        "movie": "MOVIES",
        "song": "SONGS",
        "show": "WEB SHOWS"
    }

    print("\nYOUR RECOMMENDATIONS")

    for media_type, heading in categories.items():

        print(f"\n========== {heading} ==========\n")

        items = [
            rec for rec in recommendations
            if rec[2] == media_type
        ]

        if not items:
            print("No recommendations available.")
            continue

        for mid, name, mtype, genre, rating, preference in items:

            print(
                f"ID: {mid} | "
                f"Name: {name} | "
                f"Genre: {genre} | "
                f"Rating: {rating if rating is not None else 'Not rated'} | "
                f"Genre Preference: {preference if preference is not None else 'N/A'}"
            )