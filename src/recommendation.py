from db import pool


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
            HAVING AVG(r.ratings) >= 4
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
                m.id,
                m.name,
                m.type,
                m.genre
        )

        SELECT
            mr.id,
            mr.name,
            mr.type,
            mr.genre,
            ROUND(mr.average_rating, 2),
            ROUND(up.preference_score, 2)
        FROM media_ratings mr
        JOIN user_preferences up
            ON mr.genre = up.genre
        WHERE NOT EXISTS (
            SELECT 1
            FROM reviews r
            WHERE r.userid = %s
              AND r.mediaid = mr.id
        )
        ORDER BY
            up.preference_score DESC,
            mr.average_rating DESC NULLS LAST,
            mr.review_count DESC,
            mr.id
        LIMIT %s
    """

    async with pool.connection() as conn:
        cur = await conn.execute(
            query,
            (userid, userid, k)
        )

        return await cur.fetchall()

async def show_recommendations(userid: int, k: int = 10):

    recommendations = await recommend_by_genre(userid, k)

    if not recommendations:
        print("No genre-based recommendations available.")
        return

    print(f"\nRECOMMENDATIONS FOR USER {userid}\n")

    for mid, name, media_type, genre, rating, preference in recommendations:
        print(
            f"ID: {mid} | "
            f"Name: {name} | "
            f"Type: {media_type} | "
            f"Genre: {genre} | "
            f"Rating: {rating if rating is not None else 'Not rated'} | "
            f"Genre Preference: {preference:.2f}"
        )
