import argparse
def create_parser():

    parser = argparse.ArgumentParser(
        description="Media Review System CLI"
    )

    parser.add_argument(
        "--profile",
        default="default",
        help="Session profile name; use a different one per terminal to stay logged in as different users"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    # LOGIN
    subparsers.add_parser(
        "login",
        help="Login to Media Review System"
    )

    # LOGOUT
    subparsers.add_parser(
        "logout",
        help="Logout from Media Review System"
    )

    subparsers.add_parser(
        "signup",
        help="to sign up new user"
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

    add_media.add_argument(
        "--genre",
        required=True
    )
    
    bulk_media=subparsers.add_parser(
        "bulk-media",
        help="Add media by file"
    )

    bulk_media.add_argument(
        "--file",
        required=True
    )
    
    # ADD REVIEW  -  checked
    add_review = subparsers.add_parser(
        "add-review",
        help="Add a review"
    )

    add_review.add_argument("--mid", type=int, required=True)
    add_review.add_argument(
        "--rating",
        type=int,
        choices=range(0, 6),
        required=True
    )
    add_review.add_argument("--comment", default="")
    
    # LIST MEDIA - checked
    list_media = subparsers.add_parser(
        "list-media",
        help="Fetch media by type"
    )
    
    list_media.add_argument(
        "--type",
        choices=["movies", "songs", "webshows"],
        required=True
    )

    get_all_media = subparsers.add_parser(
        "get-all-media",
        help="get list of all media present:"
    )
    
    # LIST REVIEWS - checked
    list_reviews = subparsers.add_parser(
        "list-reviews",
        help="Fetch reviews"
    )
    
    list_reviews.add_argument("--name", type=str, required=True)
    list_reviews.add_argument("--k", type=int, default=None)
    
    # BULK REVIEWS - checked
    bulk_reviews = subparsers.add_parser(
        "bulk-reviews",
        help="Insert reviews from CSV"
    )
    
    
    bulk_reviews.add_argument("--file", required=True)
    bulk_reviews.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of concurrent review workers"
    )
    
    recommend_parser = subparsers.add_parser(
        "recommend",
        help="Recommend media based on user genre preferences"
    )
    # recommend_parser.add_argument(
    #     "--user",
    #     type=int,
    #     required=True,
    #     help="User ID"
    # )

    recommend_parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of recommendations"

    )

    favorite_parser=subparsers.add_parser(
        "favorite",
        help="list your favorite list"
    )
    

    addFavorite_parser= subparsers.add_parser(
        "addfavorite",
        help="To add media in your favorite"
    )

    addFavorite_parser.add_argument(
        "--mid",
        type=int,
        required=True,
        help="add a mediaid"
    )
    removeFavorite_parser= subparsers.add_parser(
        "removeFavorite",
        help="To remove media in your favorite"
    )
    
    removeFavorite_parser.add_argument(
        "--mid",
        type=int,
        required=True,
        help="add a mediaid"
    )

    notification=subparsers.add_parser(
    "notification",
    help="Show new reviews for a favorite media"
    )
    notification.add_argument(
        "--mid",
        required=True,
        type=int,
        help="provide the media id"
    )

    return parser


def parse_args():
    parser = create_parser()
    return parser.parse_args()