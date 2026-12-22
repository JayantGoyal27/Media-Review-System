from cli import parse_args
from mediaFactory import MediaFactory
from reviewFactory import reviewFactory
import asyncio
import selectors 
async def main():
    args=parse_args()
    # EXECUTE COMMAND
    if args.command == "add-media":
        MediaFactory.createMedia(args.name, args.type)

    elif args.command == "add-review":
        reviewFactory.addReview(
            args.uid,
            args.mid,
            args.rating,
            args.comment
        )

    elif args.command == "list-media":
        MediaFactory.medialist(args.type)

    if args.command == "list-reviews":
        reviews = await reviewFactory.topK(args.name, args.k)
        if reviews:
            for rating, comment in reviews:
                print(f"RATINGS: {rating} | COMMENTS: {comment}")
        else:
            print(f"No reviews found for {args.name!r}.")

    elif args.command == "bulk-reviews":
        reviewFactory.bulk_review(args.file)

def create_event_loop():
    return asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )

if __name__ == "__main__":
    asyncio.run(main(), loop_factory=create_event_loop)
