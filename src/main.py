import argparse
from mediaFactory import MediaFactory
from reviewFactory import reviewFactory

def media():
    print("this is a media")


import argparse

def main():
    parser = argparse.ArgumentParser(
        description="Media Review System CLI"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    # ADD MEDIA
    add_media = subparsers.add_parser(
        "add-media",
        help="Add new media"
    )

    add_media.add_argument(
        "--type",
        choices=["movie", "song", "show"],
        required=True
    )

    add_media.add_argument(
        "--name",
        required=True
    )

    # ADD REVIEW
    add_review = subparsers.add_parser(
        "add-review",
        help="Add a review"
    )

    add_review.add_argument("--uid", type=int, required=True)
    add_review.add_argument("--mid", type=int, required=True)
    add_review.add_argument(
        "--rating",
        type=int,
        choices=range(0, 6),
        required=True
    )
    add_review.add_argument("--comment", default="")

    # LIST MEDIA
    list_media = subparsers.add_parser(
        "list-media",
        help="Fetch media by type"
    )

    list_media.add_argument(
        "--type",
        choices=["movies", "songs", "webshows"],
        required=True
    )

    # LIST REVIEWS
    list_reviews = subparsers.add_parser(
        "list-reviews",
        help="Fetch reviews"
    )

    list_reviews.add_argument("--name", type=str, required=True)
    list_reviews.add_argument("--k", type=int, default=None)

    # BULK REVIEWS
    bulk_reviews = subparsers.add_parser(
        "bulk-reviews",
        help="Insert reviews from CSV"
    )

    bulk_reviews.add_argument("--file", required=True)

    args = parser.parse_args()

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
