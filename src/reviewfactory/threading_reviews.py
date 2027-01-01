import csv
import threading
from concurrent.futures import ThreadPoolExecutor
from src.customlogging import logger
import psycopg
from src.db.db import DATABASE_URL
from src.reviewfactory.review_insertion import insert_review


def read_reviews(file_path, userid):

    reviews = []

    with open(
        file_path,
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.reader(file)

        for row_number, row in enumerate(reader, start=1):

            if not row:
                continue

            if len(row) != 3:
                logger.error(
                    f"INVALID CSV FORMAT AT ROW {row_number}"
                )
                continue

            try:
                mediaid, rating, comment = row

                mediaid = int(mediaid)
                rating = int(rating)

                if not 0 <= rating <= 5:
                    raise ValueError(
                        "Rating must be between 0 and 5"
                    )

            except ValueError as e:

                logger.warning(
                    f"INVALID CSV ROW {row_number} | error={e}"
                )

                continue

            reviews.append(
                (userid, mediaid, rating, comment)
            )

    return reviews


def create_batches(reviews, workers):
    return [
        reviews[i::workers]
        for i in range(workers)
        if reviews[i::workers]
    ]


def process_review_batch(reviews):
    affected_media = set()
    saved = 0

    # One connection per thread: a psycopg connection must not be shared across threads.
    # Exiting the block commits the batch (or rolls back on error) and closes the connection.
    with psycopg.connect(DATABASE_URL) as conn:

        for userid, mediaid, rating, comment in reviews:

            # Skip rows with an unknown media id instead of rolling back the whole batch.
            # Safe because insert_review raises this before any failing SQL statement.
            try:
                media_name = insert_review(conn, userid, mediaid, rating, comment)
            except ValueError as e:
                logger.warning(f"REVIEW SKIPPED | user={userid} | media={mediaid} | {e}")
                continue

            affected_media.add(media_name)
            saved += 1
            logger.info(f"REVIEW PROCESSED | user={userid} | media={mediaid} | thread={threading.current_thread().name}")

    return saved, affected_media



def submit_reviews_threaded(file_path,userid, workers=4):
    if workers < 1:
        raise ValueError("workers must be at least 1")

    reviews = read_reviews(file_path,userid)

    if not reviews:
        logger.info("NO REVIEWS FOUND IN CSV")
        return 0, set()

    batches = create_batches(reviews, workers)

    logger.info(f"STARTING THREADED IMPORT | reviews={len(reviews)} | workers={len(batches)}")

    affected_media = set()
    saved = 0

    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = executor.map(process_review_batch, batches)

        for batch_saved, media_names in results:
            saved += batch_saved
            affected_media.update(media_names)

    logger.info(f"THREADED DATABASE IMPORT COMPLETED | reviews={len(reviews)} | saved={saved}")

    return saved, affected_media