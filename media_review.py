"""
Rotten Potatoes - Movie Review CLI Application
"""

import argparse
import os
import sys

from src.cli.review_cli import ReviewCLI
from src.models.media import MediaModel
from src.models.notify import Notify

# Add src to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))


APP_NAME = "Rotten Potatoes"
APP_VERSION = "0.0.1"


def view_all_media(limit: int = 20):
    media_model = MediaModel("data/my_app.db")

    media_list = media_model.get_all_media(limit)

    if not media_list:
        print("No media found.")
        return None

    print(f"\nAvailable media (showing first {limit}):")
    for i, media in enumerate(media_list, 1):
        print(
            f"{i}. {media['media_name']} ({media['media_type']}) - {media.get('release_year', 'N/A')}"
        )


def add_review(user_id: int, media_id: int, rating: int, comment: str):
    review_cli = ReviewCLI("data/my_app.db")
    review_cli.add_review(user_id, media_id, rating, comment)


def bulk_review(user_id: int, file_name: str):
    review_cli = ReviewCLI("data/my_app.db")
    review_cli.add_bulk_reviews(user_id, file_name)


def get_notifications(user_id: int, media_id: int):
    notify_model = Notify("data/my_app.db")
    notifications = notify_model.get_notification_by_user_and_media(user_id, media_id)
    if not notifications:
        print("No notifications found.")
        return

    print(f"\nFound {len(notifications)} notification(s):\n")

    for i, notif in enumerate(notifications, 1):
        status_icon = "🔵" if notif["status"] == "unread" else "⚪"
        print(f"{i}. {status_icon} {notif['message']}")
        print(f"   Type: {notif['notification_type']}")
        print(f"   Created: {notif['created_on']}")
        print()


def main():
    parser = argparse.ArgumentParser(
        description=f"{APP_NAME} - Movie Review CLI Application"
    )

    parser.add_argument(
        "--list",
        nargs="?",
        const=True,
        metavar="limit",
        default=None,
        help="View all media (optionally specify limit)",
    )

    parser.add_argument(
        "--review",
        nargs=3,
        metavar=("media_id", "rating", "comment"),
        help="Add a review",
    )
    parser.add_argument(
        "--bulk-review", metavar="file_name", help="Add multiple reviews from a file"
    )
    parser.add_argument("--search", metavar="title", help="Search media by title")
    parser.add_argument("--top-rated", action="store_true", help="Get top-rated media")
    parser.add_argument(
        "--recommend", metavar="user_id", help="Get recommendations for a user"
    )
    parser.add_argument(
        "--notification", metavar="media_id", help="Get notifications for a media item"
    )

    args = parser.parse_args()
    user_id = 1
    # Call the appropriate function based on the arguments
    if args.list:
        if args.list is True:
            view_all_media()
        elif args.list is not None:
            view_all_media(int(args.list))
    elif args.review:
        media_id, rating, comment = args.review
        add_review(int(user_id), int(media_id), int(rating), comment)
    elif args.bulk_review:
        bulk_review(user_id, args.bulk_review)
    elif args.search:
        # search_by_title(args.search)
        pass
    elif args.top_rated:
        # get_top_rated()
        pass
    elif args.recommend:
        # get_recommendations(args.recommend)
        pass
    elif args.notification:
        get_notifications(user_id, args.notification)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
