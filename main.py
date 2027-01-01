from src.services.cli import parse_args
from src.db.db import pool
from src.mediafactory.mediaFactory import MediaFactory
from src.reviewfactory.reviewFactory import reviewFactory
from src.services.recommendation import show_recommendations
from src.auth.auth import login, validate_session, logout, signup
from src.services.notification import fetchNotification
from src.customlogging import logger

import asyncio
import selectors
import sys

import psycopg
import redis


def create_event_loop():

    return asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )


async def run_bulk_media(file):
    # Only bulk-media is async: rows are inserted concurrently through the async pool.
    async with pool:
        await MediaFactory.bulkMediaCreation(file)


def main():

    args = parse_args()
    profile = args.profile

    # LOGIN
    if args.command == "login":
        login(profile)
        return

    # LOGOUT
    if args.command == "logout":
        logout(profile)
        return

    if args.command == "signup":
        signup()
        print("PLEASE LOGIN")
        return

    # AUTHENTICATION CHECK
    user_id = validate_session(profile)

    if user_id is None:

        logger.warning("SESSION EXPIRED OR INVALID")

        print("SESSION EXPIRED OR INVALID")
        print("PLEASE LOGIN FIRST")

        return

    # EXECUTE PROTECTED COMMANDS
    if args.command == "add-media":

        logger.info(
            f"ADDING {args.name} : {args.type} : {args.genre}"
        )

        MediaFactory.createMedia(
            args.name,
            args.type,
            args.genre
        )

    elif args.command == "bulk-media":

        logger.info(
            f"ADDING EVERY ENTRY IN :{args.file}"
        )

        asyncio.run(
            run_bulk_media(args.file),
            loop_factory=create_event_loop
        )

    elif args.command == "list-media":

        logger.info(
            f"FETCHING LIST OF {args.type}"
        )

        MediaFactory.medialist(
            args.type
        )

    elif args.command == "get-all-media":

        logger.info("FETCHING ALL THE MEDIA")

        MediaFactory.lists()

    elif args.command == "add-review":

        logger.info("ADDING REVIEWS")

        reviewFactory.addReview(
            user_id,
            args.mid,
            args.rating,
            args.comment
        )

    elif args.command == "bulk-reviews":

        reviewFactory.bulk_review(
            args.file,
            user_id=user_id,
            workers=args.workers
        )

    elif args.command == "list-reviews":

        logger.info("FETCHING REVIEWS")

        reviewFactory.fetch_reviews(
            args.name,
            args.k
        )

    elif args.command == "recommend":

        if args.top < 1:
            raise ValueError(
                "--top must be a positive integer"
            )

        show_recommendations(
            userid=user_id,
            k=args.top
        )

    elif args.command == "favorite":
        MediaFactory.favorite(
            userid=user_id
        )

    elif args.command == "addfavorite":
        MediaFactory.addfavorite(
            userid=user_id,
            mid=args.mid
        )

    elif args.command == "removeFavorite":
        MediaFactory.removefavorite(
            userid=user_id,
            mid=args.mid
        )

    elif args.command == "notification":
        fetchNotification(
            userid=user_id,
            mediaid=args.mid
        )


if __name__ == "__main__":

    logger.info("STARTING THE MAIN FUNCTION")

    try:
        main()

    # Expected user/input errors: show the message only, no traceback.
    except ValueError as e:
        logger.warning(f"COMMAND REJECTED | {e}")
        print(f"ERROR: {e}")
        sys.exit(1)

    except FileNotFoundError as e:
        logger.warning(f"FILE NOT FOUND | {e.filename}")
        print(f"ERROR: FILE NOT FOUND: {e.filename}")
        sys.exit(1)

    except redis.ConnectionError:
        logger.exception("REDIS CONNECTION FAILED")
        print("ERROR: CANNOT CONNECT TO REDIS. IS IT RUNNING?")
        sys.exit(1)

    except psycopg.Error as e:
        logger.exception("DATABASE ERROR")
        print(f"DATABASE ERROR: {e.diag.message_primary or e}")
        sys.exit(1)

    except KeyboardInterrupt:
        print("\nCANCELLED")
        sys.exit(130)

    except Exception:
        logger.exception("COMMAND FAILED")
        print("UNEXPECTED ERROR. SEE LOGS.log FOR DETAILS")
        sys.exit(1)