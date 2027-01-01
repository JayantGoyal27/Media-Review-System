import os
from src.customlogging import logger
import psycopg
from dotenv import load_dotenv
from psycopg_pool import AsyncConnectionPool

load_dotenv(override=True)

DATABASE_URL = os.environ.get("DATABASE_URL")

if not DATABASE_URL:
    raise SystemExit("ERROR: DATABASE_URL is not set. Add it to the .env file.")

# FOR SYNCHRONOUS EXECUTION (single-threaded commands)
# Connecting happens at import time, before main()'s error handling, so handle failure here.
try:
    connection = psycopg.connect(DATABASE_URL, autocommit=True)
except psycopg.Error as e:
    logger.exception("DATABASE CONNECTION FAILED AT STARTUP")
    raise SystemExit(f"ERROR: CANNOT CONNECT TO DATABASE: {e}")

# FOR ASYNCHRONOUS APPROACH (bulk-media import only)
pool = AsyncConnectionPool(
    conninfo=DATABASE_URL,
    min_size=1,
    max_size=10,
    open=False
)