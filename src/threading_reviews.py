import asyncio
import csv
import logging
import threading

from concurrent.futures import ThreadPoolExecutor

from db import create_pool, create_event_loop

logger = logging.getLogger(__name__)


def read_reviews(file_path):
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

            if len(row) != 4:
                raise ValueError(
                    f"Invalid CSV format at row {row_number}"
                )

            userid, mediaid, rating, comment = row

            userid = int(userid)
            mediaid = int(mediaid)
            rating = int(rating)

            if not 0 <= rating <= 5:
                raise ValueError(
                    f"Invalid rating at row {row_number}"
                )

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

    worker_pool = create_pool()

    async with worker_pool:

        for userid, mediaid, rating, comment in reviews:

            async with worker_pool.connection() as conn:

                await conn.execute(
                    """
                    INSERT INTO reviews
                    (userid, mediaid, ratings, comments)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (userid, mediaid, rating, comment)
                )

            logger.info(
                f"REVIEW INSERTED | "
                f"user={userid} | media={mediaid} | "
                f"thread={threading.current_thread().name}"
            )


def worker(reviews):

    asyncio.run(
        process_review_batch(reviews),
        loop_factory=create_event_loop
    )


def submit_reviews_threaded(file_path, workers=4):

    if workers < 1:
        raise ValueError("workers must be at least 1")

    reviews = read_reviews(file_path)

    if not reviews:
        logger.info("NO REVIEWS FOUND IN CSV")
        return

    batches = create_batches(reviews, workers)

    logger.info(
        f"STARTING THREADED IMPORT | "
        f"reviews={len(reviews)} | workers={workers}"
    )

    with ThreadPoolExecutor(max_workers=workers) as executor:

        list(
            executor.map(
                worker,
                batches
            )
        )

    logger.info(
        f"THREADED IMPORT COMPLETED | "
        f"reviews={len(reviews)}"
    )

    print(
        f"Successfully processed {len(reviews)} reviews "
        f"using {workers} workers"
    )