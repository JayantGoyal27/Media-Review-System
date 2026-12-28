from cli import parse_args
from db import pool
from mediaFactory import MediaFactory
from reviewFactory import reviewFactory
from recommendation import show_recommendations
from auth import login, validate_session, logout, signup
from notification import fetchNotification
from customlogging import logger

import asyncio
import selectors


async def main():

    args = parse_args()

    # LOGIN
    if args.command == "login":

        async with pool:
            logger.info("DATABASE CONNECTION ESTABLISHED")

            await login()
        return

    # LOGOUT
    if args.command == "logout":

        await logout()
        return

    if args.command == "signup":
        async with pool:
            await signup()
            print("PLEASE LOGIN")
        return
    # AUTHENTICATION CHECK
    user_id = await validate_session()

    if user_id is None:

        logger.warning("SESSION EXPIRED OR INVALID")

        print("SESSION EXPIRED OR INVALID")
        print("PLEASE LOGIN FIRST")

        return

    # EXECUTE PROTECTED COMMANDS
    async with pool:   
        logger.info("CONNECTION ESTABLISHED")

        if args.command == "add-media":

            logger.info(
                f"ADDING {args.name} : {args.type} : {args.genre}"
            )

            await MediaFactory.createMedia(
                args.name,
                args.type,
                args.genre
            )

        elif args.command == "bulk-media":

            logger.info(
                f"ADDING EVERY ENTRY IN :{args.file}"
            )

            await MediaFactory.bulkMediaCreation(
                args.file
            )

        elif args.command == "list-media":

            logger.info(
                f"FETCHING LIST OF {args.type}"
            )

            await MediaFactory.medialist(
                args.type
            )

        elif args.command == "get-all-media":

            logger.info("FETCHING ALL THE MEDIA")

            await MediaFactory.lists()

        elif args.command == "add-review":

            logger.info("ADDING REVIEWS")

            await reviewFactory.addReview(
                user_id,
                args.mid,
                args.rating,
                args.comment
            )

        elif args.command == "bulk-reviews":

            await reviewFactory.bulk_review(
                args.file,
                user_id=user_id,
                workers=args.workers
            )

        elif args.command == "list-reviews":

            logger.info("FETCHING REVIEWS")

            await reviewFactory.fetch_reviews(
                args.name,
                args.k
            )

        elif args.command == "recommend":

            if args.top < 1:
                logger.error(
                    "--top must be a positive integer"
                )
                raise ValueError(
                    "--top must be a positive integer"
                )

            await show_recommendations(
                userid=user_id,
                k=args.top
            )

        elif args.command == "favorite":
            await MediaFactory.favorite(
                userid=user_id
            )

        elif args.command == "addfavorite":
            await MediaFactory.addfavorite(
                userid=user_id,
                mid=args.mid
            )

        elif args.command == "removeFavorite":
            await MediaFactory.removefavorite(
                userid=user_id,
                mid=args.mid
            )

        elif args.command == "notification":
            await fetchNotification(
                userid=user_id,
                mediaid=args.mid
        )
        logger.info("CONNECTION ENDED")


def create_event_loop():

    return asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )


if __name__ == "__main__":

    logger.info("STARTING THE MAIN FUNCTION")

    try:

        asyncio.run(
            main(),
            loop_factory=create_event_loop
        )

    except Exception:

        logger.exception("COMMAND FAILED")
        raise