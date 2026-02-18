"""
Rotten Potatoes - Movie Review CLI Application
"""

import argparse
import os
import sys
import uuid

from cryptography.fernet import Fernet

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
from src.auth.user_auth import UserAuth
from src.cli.review_cli import ReviewCLI
from src.models.media import MediaModel
from src.models.notify import Notify
from src.util.recommendation import RecommendationModel

# Add src to Python path


APP_NAME = "Rotten Potatoes"
APP_VERSION = "0.0.1"


SESSION_FILE = os.path.expanduser("~/.mycli_session")
HARDCODED_KEY = b"aqc-aj_uuQcZUMkCejoRhQWViTYlL-PAPdox_pvhq4k="


def set_session(user_id):
    f = Fernet(HARDCODED_KEY)
    session_id = str(uuid.uuid4())
    data = f"{user_id}:{session_id}".encode()
    encrypted = f.encrypt(data)
    with open(SESSION_FILE, "wb") as f_out:
        f_out.write(encrypted)
    print("Session set.")
    return True, user_id


def get_session():
    if not os.path.exists(SESSION_FILE):
        return None
    f = Fernet(HARDCODED_KEY)
    with open(SESSION_FILE, "rb") as f_in:
        encrypted = f_in.read()
    try:
        decrypted = f.decrypt(encrypted).decode()
        user_id, session_id = decrypted.split(":", 1)
        return user_id
    except Exception as e:
        print("Failed to decrypt session:", e)
        return None


def sign_in_or_create_account():
    print("1. Sign In")
    print("2. Create Account")
    print("3. Exit")
    choice = input("Select an option: ")
    if choice == "1":
        username = input("Username: ")
        password = input("Password: ")
        auth = UserAuth("data/my_app.db")
        success, _ = auth.sign_in(username, password)
        if not success:
            print("Invalid credentials.")
            return False, None, None
        result = auth.get_user_by_username(username)
        user_id = None
        if result is not None:
            user_id = result["user_id"]
        if success and user_id is not None:
            succ, user_id = set_session(user_id)
            return succ, user_id, username
        return False, None, None
    elif choice == "2":
        username = input("Choose a username: ")
        password = input("Choose a password: ")
        auth = UserAuth("data/my_app.db")
        success, _ = auth.create_user(username, password)
        if not success:
            print("Invalid credentials.")
            return False, None, None
        result = auth.get_user_by_username(username)
        user_id = None
        if result is not None:
            user_id = result["user_id"]
        if success and user_id is not None:
            succ, user_id = set_session(user_id)
            return succ, user_id, username
        return False, None, None
    else:
        return False, None, None


def logout():
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)
        print("Logged out. Session file deleted.")
    else:
        print("No session file found. Already logged out.")


def view_all_media(args):
    limit = getattr(args, "limit", 20)
    media_model = MediaModel("data/my_app.db")
    media_list = media_model.get_all_media(limit)

    if not media_list:
        print("No media found.")
        return None

    print(f"\nAvailable media (showing first {limit}):\n")
    print(
        f"{'No.':<4} {'Name':<30} {'Type':<12} {'Year':<6} {'ID':<6} {'Avg Rating':<11} {'#Ratings':<9}"
    )
    print("-" * 90)
    for i, media in enumerate(media_list, 1):
        avg_rating = media.get("average_rating", 0)
        total_reviews = media.get("total_reviews", 0)
        print(
            f"{i:<4} {media['media_name'][:28]:<30} {media['media_type']:<12} {media.get('release_year', 'N/A'):<6} {media.get('media_id', 'N/A'):<6} {avg_rating:<11.2f} {total_reviews:<9}"
        )


def add_review(user_id: int, media_id: int, rating: int, comment: str):
    review_cli = ReviewCLI("data/my_app.db")
    review_cli.add_review(user_id, media_id, rating, comment)


def bulk_review(user_id: int, file_name: str):
    review_cli = ReviewCLI("data/my_app.db")
    review_cli.add_bulk_reviews(user_id, file_name)


def get_notifications(user_id: int, media_id: int):
    notify_model = Notify("data/my_app.db")
    notifications = notify_model.get_notifications_by_user_and_media(user_id, media_id)
    if not notifications:
        print("No notifications found.")
        return
    print(f"\nFound {len(notifications)} notification(s):\n")
    for i, notif in enumerate(notifications, 1):
        status_icon = "🔵" if notif["status"] == "unread" else "⚪"
        print(f"{i}. {status_icon} {notif['message']}")
        print(f"   Type: {notif['notification_type']}")
        print(f"   Status: {notif['status']}")
        print(f"   Created: {notif['created_on']}")
        print()


def search_by_title(title: str):
    media_model = MediaModel("data/my_app.db")
    results = media_model.search_media(title)

    if not results:
        print(f"No media found matching '{title}'.")
        return

    print(f"\nSearch results for '{title}':\n")
    print(
        f"{'No.':<4} {'Name':<30} {'Type':<12} {'Year':<6} {'ID':<6} {'Avg Rating':<11} {'#Ratings':<9}"
    )
    print("-" * 90)
    for i, media in enumerate(results, 1):
        avg_rating = media.get("average_rating", 0)
        total_reviews = media.get("total_reviews", 0)
        print(
            f"{i:<4} {media['media_name'][:28]:<30} {media['media_type']:<12} {media.get('release_year', 'N/A'):<6} {media.get('media_id', 'N/A'):<6} {avg_rating:<11.2f} {total_reviews:<9}"
        )


def get_top_rated(args):
    n = getattr(args, "limit", 10)
    media_model = MediaModel("data/my_app.db")
    top_media = media_model.get_top_rated_media(n)

    if not top_media:
        print("No rated media found.")
        return

    print(f"\nTop {n} Rated Media:\n")
    print(
        f"{'No.':<4} {'Name':<30} {'Type':<12} {'Year':<6} {'ID':<6} {'Avg Rating':<11} {'#Ratings':<9}"
    )
    print("-" * 90)
    for i, media in enumerate(top_media, 1):
        avg_rating = media.get("average_rating", 0)
        total_reviews = media.get("total_reviews", 0)
        print(
            f"{i:<4} {media['media_name'][:28]:<30} {media['media_type']:<12} {media.get('release_year', 'N/A'):<6} {media.get('media_id', 'N/A'):<6} {avg_rating:<11.2f} {total_reviews:<9}"
        )


def handle_recommendations(args):
    """Handle all recommendation-related commands"""
    rec_model = RecommendationModel("data/my_app.db")

    if args.recommend:
        user_id = args.recommend
        algorithm = getattr(args, "algorithm", "SVD")
        limit = getattr(args, "limit", 10)
        media_type = getattr(args, "media_type", None)

        if media_type:
            success, message, recommendations = (
                rec_model.get_media_recommendations_for_user(user_id, media_type, limit)
            )
        else:
            success, message, recommendations = rec_model.get_user_recommendations(
                user_id, limit, algorithm
            )

        if success:
            print(f"\n🎯 {message}")
            print("=" * 70)

            for i, rec in enumerate(recommendations, 1):
                print(f"\n{i}. {rec['media_name']} ({rec['media_type']})")
                print(
                    f"   Average Rating: {rec['average_rating']:.1f}/5.0 ({rec['total_reviews']} reviews)"
                )
                print(f"   Predicted Rating: {rec['recommendation_score']:.1f}/5.0")
                print(f"   Algorithm: {rec['recommendation_type']}")

                # Get explanation
                success_exp, explanation = rec_model.get_recommendation_explanation(
                    user_id, rec["media_id"]
                )
                if success_exp:
                    print(f"   Details: {explanation}")
        else:
            print(f"❌ {message}")

    elif args.trending:
        limit = getattr(args, "limit", 10)
        days = getattr(args, "days", 30)

        success, message, trending = rec_model.get_trending_media(limit, days)

        if success:
            print(f"\n🔥 {message} (Last {days} days)")
            print("=" * 60)

            for i, media in enumerate(trending, 1):
                print(f"\n{i}. {media['media_name']} ({media['media_type']})")
                print(f"   Recent Reviews: {media['recent_reviews']}")
                print(f"   Recent Avg Rating: {media['recent_avg_rating']:.1f}/5.0")
                print(f"   Overall Rating: {media['average_rating']:.1f}/5.0")
                print(f"   Trending Score: {media['trending_score']:.2f}")
        else:
            print(f"❌ {message}")

    elif args.performance:
        success, message, performance = rec_model.get_model_performance()

        if success:
            print(f"\n📊 {message}")
            print("=" * 40)
            print(
                f"RMSE: {performance['rmse_mean']:.3f} (±{performance['rmse_std']:.3f})"
            )
            print(
                f"MAE:  {performance['mae_mean']:.3f} (±{performance['mae_std']:.3f})"
            )
            print(f"Training Time: {performance['fit_time_mean']:.3f}s")
            print(f"Prediction Time: {performance['test_time_mean']:.3f}s")
        else:
            print(f"❌ {message}")

    elif args.similar_users:
        user_id = args.similar_users
        limit = getattr(args, "limit", 5)

        success, message, similar_users = rec_model.get_similar_users(user_id, limit)

        if success:
            print(f"\n👥 {message}")
            print("=" * 60)

            for i, user in enumerate(similar_users, 1):
                print(f"\n{i}. {user['username']} (ID: {user['user_id']})")
                print(f"   Similarity Score: {user['similarity_score']:.3f}")
                print(f"   Reviews: {user['review_count']}")
                print(f"   Average Rating: {user['avg_rating']:.1f}/5.0")
        else:
            print(f"❌ {message}")

    elif args.user_stats:
        user_id = args.user_stats

        success, message, stats = rec_model.get_user_stats(user_id)

        if success:
            print(f"\n📈 User Statistics (ID: {user_id})")
            print("=" * 50)
            print(f"Total Reviews: {stats['total_reviews']}")
            print(f"Average Rating: {stats['avg_rating']:.2f}/5.0")
            print(
                f"Rating Range: {stats['min_rating']:.0f} - {stats['max_rating']:.0f}"
            )
            print(f"Unique Media Reviewed: {stats['unique_media']}")

            if "preferences" in stats:
                print("\nMedia Type Preferences:")
                for pref in stats["preferences"]:
                    print(
                        f"  {pref['media_type']}: {pref['count']} reviews (avg: {pref['avg_rating']:.1f})"
                    )
        else:
            print(f"❌ {message}")

    elif args.retrain:
        algorithm = getattr(args, "algorithm", "SVD")

        success, message = rec_model.retrain_model(algorithm)

        if success:
            print(f"✅ {message}")
        else:
            print(f"❌ {message}")


def main():
    parser = argparse.ArgumentParser(
        description=f"{APP_NAME} - Movie Review CLI Application"
    )

    parser.add_argument("--list", action="store_true", help="Get top-rated media")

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
    # recommendation-related arguments
    parser.add_argument(
        "--recommend", metavar="user_id", help="Get recommendations for a user"
    )
    parser.add_argument("--trending", action="store_true", help="Show trending media")
    # notification-related arguments
    parser.add_argument(
        "--notification", metavar="media_id", help="Get notifications for a media item"
    )
    # general utility arguments
    parser.add_argument(
        "--limit", type=int, default=10, help="Number of results to return"
    )
    parser.add_argument(
        "--days", type=int, default=30, help="Days for trending calculation"
    )

    parser.add_argument(
        "--logout", action="store_true", help="Logout and clear session"
    )

    # do sign in before starting
    user_id = get_session()
    auth = UserAuth("data/my_app.db")
    username = auth.get_user_by_id(user_id)["username"] if user_id else None
    if user_id is None:
        print("Please sign in to continue.")
        success, user_id, username = sign_in_or_create_account()
        if not success:
            print("Sign in failed. Exiting.")
            return

        print(f"Welcome, {username}!")
    else:
        print(f"Welcome back, {username}!")

    user_id = int(user_id)

    args = parser.parse_args()
    # Call the appropriate function based on the arguments
    if args.list:
        view_all_media(args)
    elif args.review:
        media_id, rating, comment = args.review
        add_review(user_id, int(media_id), int(rating), comment)
    elif args.bulk_review:
        bulk_review(user_id, args.bulk_review)
    elif args.search:
        search_by_title(args.search)
    elif args.top_rated:
        get_top_rated(args)
    elif args.recommend or args.trending:
        handle_recommendations(args)
    elif args.notification:
        get_notifications(user_id, args.notification)
    elif args.logout:
        logout()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
