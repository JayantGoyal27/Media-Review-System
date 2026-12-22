from cli import parse_args
from db import pool
from mediaFactory import MediaFactory
from reviewFactory import reviewFactory
import asyncio
import selectors 
async def main():
    args=parse_args()
    # EXECUTE COMMAND
    async with pool:

        if args.command == "add-media":
            await MediaFactory.createMedia(args.name, args.type)

        elif args.command == "bulk-media":
            await MediaFactory.bulkMediaCreation(args.file)

        elif args.command == "list-media":
            await MediaFactory.medialist(args.type)

        elif args.command == "get-all-media":
            await MediaFactory.lists()

        elif args.command == "add-review":
            await reviewFactory.addReview(
                args.uid,
                args.mid,
                args.rating,
                args.comment
            )

        elif args.command == "bulk-reviews":
            await reviewFactory.bulk_review(args.file)

        elif args.command == "list-reviews":
            reviews = await reviewFactory.topK(args.name, args.k)
            if reviews:
                for rating, comment in reviews:
                    print(f"RATINGS: {rating} | COMMENTS: {comment}")
            else:
                print(f"No reviews found for {args.name!r}.")


def create_event_loop():
    return asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )

if __name__ == "__main__":
    asyncio.run(main(), loop_factory=create_event_loop)
