import os

import psycopg
from dotenv import load_dotenv
from psycopg_pool import AsyncConnectionPool

load_dotenv(override=True)

DATABASE_URL = os.environ.get("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Add it to the .env file.")

# FOR SYNCHRONOUS EXECUTION (single-threaded commands)
connection = psycopg.connect(DATABASE_URL, autocommit=True)

# FOR ASYNCHRONOUS APPROACH (bulk-media import only)
pool = AsyncConnectionPool(
    conninfo=DATABASE_URL,
    min_size=1,
    max_size=10,
    open=False
)