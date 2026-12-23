from cli import parse_args
from db import pool
from mediaFactory import MediaFactory
from reviewFactory import reviewFactory
from recommendation import show_recommendations
from customlogging import logger
import threading_reviews
import asyncio
import selectors 
async def main():
    args=parse_args()
    # EXECUTE COMMAND
    
    async with pool:
        logger.info("CONNECTION STABLISHED")
        if args.command == "add-media":
            logger.info(f"ADDING {args.name} : {args.type} : {args.genre}")
            await MediaFactory.createMedia(args.name, args.type, args.genre)

        elif args.command == "bulk-media":
            logger.info(f"ADDING EVERY ENTRY IN :{args.file}")
            await MediaFactory.bulkMediaCreation(args.file)

        elif args.command == "list-media":
            logger.info(f"FETCHING LIST OF {args.type}")
            await MediaFactory.medialist(args.type)

        elif args.command == "get-all-media":
            logger.info("FETCHING ALL THE MEDIA")
            await MediaFactory.lists()

        elif args.command == "add-review":
            logger.info("ADDING REVIEWS")
            await reviewFactory.addReview(
                args.uid,
                args.mid,
                args.rating,
                args.comment
            )

        # elif args.command == "bulk-reviews":
        #     logger.info(f"ADDING EVERY ENTRY IN :{args.file}")
        #     await reviewFactory.bulk_review(args.file)
        elif args.command == "bulk-reviews":
            # await asyncio.to_thread(
            #     threading_reviews.submit_reviews_threaded,
            #     args.file,
            #     args.workers
            # )
            threading_reviews.submit_reviews_threaded(args.file,args.workers)

        elif args.command == "list-reviews":
            logger.info("FETCHING REVIEWS")
            await reviewFactory.topK(args.name, args.k)

        elif args.command == "recommend":
            if args.top < 1:
                parser.error("--top must be a positive integer")

            async with pool:
                await show_recommendations(
                    userid=args.user,
                    k=args.top
                )
            

    logger.info("CONNECTION ENDED")



def create_event_loop():
    return asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )

if __name__ == "__main__":
    logger.info("STARTING THE MAIN FUNCTION")
    try:
        asyncio.run(main(), loop_factory=create_event_loop)
    except Exception:
        logger.exception("COMMAND FAILED")
        raise
