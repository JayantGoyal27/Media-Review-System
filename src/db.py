# FOR SYNCRONOUS EXECUTION
# import psycopg
# connection=psycopg.connect(dbname="media_review",
#                       user="postgres",
#                       host="localhost",
#                       password="Jayant.123",
#                       port=5432)

#FOR ASYNCRONOUS APPROACH:
import os
import asyncio
import selectors
from psycopg_pool import AsyncConnectionPool
DATABASE_URL="postgresql://postgres:Jayant.123@localhost:5432/media_review"
pool = AsyncConnectionPool(
    # conninfo=os.environ[], 
    conninfo=DATABASE_URL,
    min_size=2,
    max_size=20,
    open=False,
)
def create_pool():
    return AsyncConnectionPool(
        conninfo=DATABASE_URL,
        min_size=1,
        max_size=2,
        open=False
    )
def create_event_loop():
    return asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )
# FOR ACHIEVING ASYNCRONOUS EXECUTION FOR SQL ALCEMY
# from sqlalchemy import create_engine

# user = "root"
# password = "Jayant.123"
# host = "localhost"
# port = 5432
# database = "postgres"

# def get_connection():
#     engine = create_engine(
#         f"postgresql://{user}:{password}@{host}:{port}/{database}"
#     )
#     return engine

# if __name__ == "__main__":

#     try:
#         engine = get_connection()
#         print(f"Connection to the {host} for user {user} created successfully.")

#     except Exception as ex:
#         print("Connection could not be made due to the following error:\n", ex)