# FOR SYNCRONOUS EXECUTION
# import psycopg
# connection=psycopg.connect(dbname="media_review",
#                       user="postgres",
#                       host="localhost",
#                       password="Jayant.123",
#                       port=5432)

#FOR ASYNCRONOUS APPROACH:
import asyncio

from psycopg_pool import AsyncConnectionPool


DATABASE_URL = "postgresql://postgres:Jayant.123@localhost:5432/media_review"


pool = AsyncConnectionPool(
    conninfo=DATABASE_URL,
    min_size=1,
    max_size=10,
    open=False
)

def create_pool():

    return AsyncConnectionPool(
        conninfo=DATABASE_URL,
        min_size=1,
        max_size=4,
        open=False
    )


def create_event_loop():
    return asyncio.SelectorEventLoop()