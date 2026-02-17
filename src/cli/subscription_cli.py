"""
CLI interface for managing media subscriptions
"""

from src.models.media import MediaModel
from src.models.media_subscription import MediaSubscribed
from src.models.notify import Notify


class SubscriptionCLI:
    """CLI handler for media subscriptions"""

    def __init__(self, db_path: str = "data/my_app.db"):
        self.subscription_model = MediaSubscribed(db_path)
        self.media_model = MediaModel(db_path)
        self.notify_model = Notify(db_path)

    def show_menu(self, user_id: int):
        """Show subscription management menu"""
        while True:
            print("\n" + "=" * 60)
            print("SUBSCRIPTION MANAGEMENT")
            print("=" * 60)
            print("1. Show my subscriptions")
            print("2. Subscribe to media")
            print("3. Unsubscribe from media")
            print("4. Show subscription notifications")
            print("5. Mark notifications as read")
            print("6. Back to main menu")

            choice = input("\nEnter your choice (1-6): ").strip()

            if choice == "1":
                self.show_subscriptions(user_id)
            elif choice == "2":
                self.subscribe_to_media(user_id)
            elif choice == "3":
                self.unsubscribe_from_media(user_id)
            elif choice == "4":
                self.show_notifications(user_id)
            elif choice == "5":
                self.mark_notifications_read(user_id)
            elif choice == "6":
                break
            else:
                print("Invalid choice. Please try again.")

    def show_subscriptions(self, user_id: int):
        """Show user's media subscriptions"""
        print("\n" + "=" * 60)
        print("MY SUBSCRIPTIONS")
        print("=" * 60)

        subscriptions = self.subscription_model.get_user_subscriptions(user_id)

        if not subscriptions:
            print("You haven't subscribed to any media yet.")
            return

        print(f"\nFound {len(subscriptions)} subscription(s):\n")

        for i, sub in enumerate(subscriptions, 1):
            print(f"{i}. {sub['media_name']} ({sub['media_type']})")
            print(f"   Subscribed on: {sub['created_on']}")
            if "average_rating" in sub and sub["average_rating"]:
                print(
                    f"   Average Rating: {'⭐' * round(sub['average_rating'])} ({sub['average_rating']:.1f}/5.0)"
                )
            if "total_reviews" in sub:
                print(f"   Total Reviews: {sub['total_reviews']}")
            print()

    def subscribe_to_media(self, user_id: int):
        """Subscribe to new media"""
        print("\n" + "=" * 60)
        print("SUBSCRIBE TO MEDIA")
        print("=" * 60)

        # First, let user search or browse media
        print("\nHow would you like to find media?")
        print("1. Search by name")
        print("2. Browse all media")
        print("3. Enter media ID directly")
        print("4. Cancel")

        choice = input("\nEnter choice (1-4): ").strip()

        media_id = None

        if choice == "1":
            query = input("\nEnter search term: ").strip()
            results = self.media_model.search_media(query)

            if not results:
                print("No media found matching your search.")
                return

            print("\nSearch results:")
            for i, media in enumerate(results, 1):
                print(f"{i}. {media['media_name']} ({media['media_type']})")
                if media.get("release_year"):
                    print(f"   Year: {media['release_year']}")
                if media.get("average_rating"):
                    print(
                        f"   Rating: {'⭐' * round(media['average_rating'])} ({media['average_rating']:.1f}/5.0)"
                    )
                print()

            while True:
                try:
                    idx = int(
                        input(
                            f"Select media (1-{len(results)}) or 0 to cancel: "
                        ).strip()
                    )
                    if idx == 0:
                        return
                    if 1 <= idx <= len(results):
                        media_id = results[idx - 1]["media_id"]
                        break
                except ValueError:
                    print("Please enter a valid number.")

        elif choice == "2":
            results = self.media_model.get_all_media(50)  # Limit to 50 for browsing

            if not results:
                print("No media found in database.")
                return

            print("\nAvailable media:")
            for i, media in enumerate(results, 1):
                print(f"{i}. {media['media_name']} ({media['media_type']})")
                if media.get("release_year"):
                    print(f"   Year: {media['release_year']}")
                if media.get("average_rating"):
                    print(
                        f"   Rating: {'⭐' * round(media['average_rating'])} ({media['average_rating']:.1f}/5.0)"
                    )
                print()

            while True:
                try:
                    idx = int(
                        input(
                            f"Select media (1-{len(results)}) or 0 to cancel: "
                        ).strip()
                    )
                    if idx == 0:
                        return
                    if 1 <= idx <= len(results):
                        media_id = results[idx - 1]["media_id"]
                        break
                except ValueError:
                    print("Please enter a valid number.")

        elif choice == "3":
            try:
                media_id = int(input("Enter media ID: ").strip())
                media = self.media_model.get_media_by_id(media_id)
                if not media:
                    print("Media not found with that ID.")
                    return
                print(f"\nSelected: {media['media_name']} ({media['media_type']})")
                confirm = input("Is this correct? (y/N): ").strip().lower()
                if confirm != "y":
                    return
            except ValueError:
                print("Invalid media ID.")
                return
        else:
            return

        if media_id:
            # Check if already subscribed
            if self.subscription_model.is_subscribed(user_id, media_id):
                print("You are already subscribed to this media.")
                return

            # Subscribe
            success, message = self.subscription_model.subscribe_to_media(
                user_id, media_id
            )

            if success:
                print("✅ " + message)
            else:
                print("❌ " + message)

    def unsubscribe_from_media(self, user_id: int):
        """Unsubscribe from media"""
        print("\n" + "=" * 60)
        print("UNSUBSCRIBE FROM MEDIA")
        print("=" * 60)

        subscriptions = self.subscription_model.get_user_subscriptions(user_id)

        if not subscriptions:
            print("You haven't subscribed to any media yet.")
            return

        print("\nYour subscriptions:")
        for i, sub in enumerate(subscriptions, 1):
            print(f"{i}. {sub['media_name']} ({sub['media_type']})")
            print(f"   Subscribed on: {sub['created_on']}")
            print()

        while True:
            try:
                idx = int(
                    input(
                        f"Select media to unsubscribe from (1-{len(subscriptions)}) or 0 to cancel: "
                    ).strip()
                )
                if idx == 0:
                    return
                if 1 <= idx <= len(subscriptions):
                    media_id = subscriptions[idx - 1]["media_id"]

                    # Confirm
                    confirm = (
                        input(
                            f"Are you sure you want to unsubscribe from '{subscriptions[idx - 1]['media_name']}'? (y/N): "
                        )
                        .strip()
                        .lower()
                    )
                    if confirm != "y":
                        return

                    # Unsubscribe
                    success, message = self.subscription_model.unsubscribe_from_media(
                        user_id, media_id
                    )

                    if success:
                        print("✅ " + message)
                    else:
                        print("❌ " + message)
                    break
            except ValueError:
                print("Please enter a valid number.")

    def show_notifications(self, user_id: int):
        """Show subscription notifications"""
        print("\n" + "=" * 60)
        print("SUBSCRIPTION NOTIFICATIONS")
        print("=" * 60)

        # Get unread count
        unread_count = self.notify_model.get_unread_count(user_id)
        print(f"\nYou have {unread_count} unread notification(s)")

        # Ask for filter
        print("\nShow notifications:")
        print("1. Unread only")
        print("2. All notifications")
        print("3. Cancel")

        choice = input("\nEnter choice (1-3): ").strip()

        if choice == "1":
            notifications = self.notify_model.get_user_notifications(
                user_id, status="unread"
            )
        elif choice == "2":
            notifications = self.notify_model.get_user_notifications(user_id)
        else:
            return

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

    def mark_notifications_read(self, user_id: int):
        """Mark notifications as read"""
        print("\n" + "=" * 60)
        print("MARK NOTIFICATIONS AS READ")
        print("=" * 60)

        unread_notifications = self.notify_model.get_user_notifications(
            user_id, status="unread"
        )

        if not unread_notifications:
            print("No unread notifications.")
            return

        print("\nUnread notifications:")
        for i, notif in enumerate(unread_notifications, 1):
            print(f"{i}. {notif['message']}")
            print(f"   Type: {notif['notification_type']}")
            print(f"   Created: {notif['created_on']}")
            print()

        print("\nOptions:")
        print("1. Mark all as read")
        print("2. Mark specific notification as read")
        print("3. Cancel")

        choice = input("\nEnter choice (1-3): ").strip()

        if choice == "1":
            success, message, count = self.notify_model.mark_all_as_read(user_id)
            if success:
                print(f"✅ Marked {count} notification(s) as read")
            else:
                print("❌ " + message)

        elif choice == "2":
            while True:
                try:
                    idx = int(
                        input(
                            f"Select notification (1-{len(unread_notifications)}) or 0 to cancel: "
                        ).strip()
                    )
                    if idx == 0:
                        return
                    if 1 <= idx <= len(unread_notifications):
                        notify_id = unread_notifications[idx - 1]["notify_id"]
                        success, message = self.notify_model.mark_notification_as_read(
                            notify_id, user_id
                        )
                        if success:
                            print("✅ " + message)
                        else:
                            print("❌ " + message)
                        break
                except ValueError:
                    print("Please enter a valid number.")
