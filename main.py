import argparse

def media():
    print("this is a media")


def main():
    print("Hello from media-review-system!")
    parser=argparse.ArgumentParser(description="this is for fecting list of media")
    subparser=parser.add_subparsers(
        dest="command",
        required=True
    )
    list_parser=subparser.add_parser("list")
    list_parser.set_defaults(func=media)
    args=parser.parse_args()
    args.func()

if __name__ == "__main__":
    main()
