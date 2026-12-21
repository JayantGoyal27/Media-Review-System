from cli import parse_args
from mediaFactory import MediaFactory
from reviewFactory import reviewFactory

def main():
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

    elif args.command == "list-reviews":
        reviews = reviewFactory.topK(args.name, args.k)
        if reviews:
            for rating, comment in reviews:
                print(f"RATINGS: {rating} | COMMENTS: {comment}")
        else:
            print(f"No reviews found for {args.name!r}.")

    elif args.command == "bulk-reviews":
        reviewFactory.bulk_review(args.file)


if __name__ == "__main__":
    main()
