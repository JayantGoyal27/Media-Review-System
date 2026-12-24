import asyncio
import csv
import threading
from concurrent.futures import ThreadPoolExecutor
from customlogging import logger
from db import create_pool, create_event_loop
from review_repository import insert_review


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


async def process_review_batch(reviews):
    affected_media = set()

    worker_pool = create_pool()

    async with worker_pool:

        async with worker_pool.connection() as conn:

            for userid, mediaid, rating, comment in reviews:

                media_name = await insert_review(conn, userid, mediaid, rating, comment)
                affected_media.add(media_name)
                logger.info(f"REVIEW PROCESSED | user={userid} | media={mediaid} | thread={threading.current_thread().name}")

    return affected_media


def worker(reviews):
    return asyncio.run(
        process_review_batch(reviews),
        loop_factory=create_event_loop
    )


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

    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = executor.map(worker,batches)

        for media_names in results:
            affected_media.update(media_names)

    logger.info(f"THREADED DATABASE IMPORT COMPLETED | reviews={len(reviews)}")

    return len(reviews), affected_media