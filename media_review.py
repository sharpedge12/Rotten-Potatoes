"""
Rotten Potatoes - Movie Review CLI Application
"""

import os
import sys

# Add src to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from src.auth.user_auth import UserAuth
from src.cli.review_cli import ReviewCLI
from src.cli.subscription_cli import SubscriptionCLI
from src.models import initialize_all_models

APP_NAME = "Rotten Potatoes"
APP_VERSION = "0.0.1"


def main():
    """Main entry point for the program"""
    print(f"Welcome to {APP_NAME} v{APP_VERSION}")
    print("-" * 40)

    # Initialize database
    if not initialize_all_models("data/my_app.db"):
        print("❌ Database initialization failed!")
        return

    # Initialize authentication and review CLI
    auth_cli = UserAuth("data/my_app.db")
    review_cli = ReviewCLI("data/my_app.db")
    subscription_cli = SubscriptionCLI("data/my_app.db")
    current_user = None

    # Main application loop
    while True:
        user_id = current_user["user_id"] if current_user else None

        print("\n" + "=" * 60)
        print("MAIN MENU")
        print("=" * 60)
        print("Review Management:")
        print("  1. Create account")
        print("  2. Sign in")
        print("  3. View profile")
        print("  4. Show my reviews")
        print("  5. Add review")
        print("  6. Update review")
        print("  7. Delete review")
        print("  8. Add bulk reviews")
        print("  9. Review statistics")
        print()
        print("Other:")
        print(" 10. Browse media")
        print(" 11. Logout")
        print(" 12. Exit")
        print()
        print("Subscription Management:")  # Add this section
        print("  13. Manage subscriptions")
        print()
        choice = input("\nEnter your choice (1-12): ").strip()
        # Review Management
        if choice == "1":
            username = input("Enter your username: ").strip()
            password = input("Enter your password: ").strip()
            auth_cli.create_user(username, password)
        elif choice == "2":
            username = input("Enter your username: ").strip()
            password = input("Enter your password: ").strip()

            success, message, current_user = auth_cli.authenticate_and_get_user(
                username, password
            )
            if not success:
                print(f"❌ {message}")
            else:
                print(f"✅ Welcome back, {username}!")

        elif choice == "3" and user_id:
            print(f"👤 User Profile for {current_user['username']}")
            print(f"User ID: {current_user['user_id']}")
        elif choice == "4" and user_id:
            review_cli.show_reviews(user_id)
        elif choice == "5" and user_id:
            review_cli.add_review(user_id)
        elif choice == "6" and user_id:
            review_cli.update_review(user_id)
        elif choice == "7" and user_id:
            review_cli.delete_review(user_id)
        elif choice == "8" and user_id:
            review_cli.add_bulk_reviews(user_id)
        elif choice == "9" and user_id:
            review_cli.show_review_stats(user_id)

        # Other
        elif choice == "10":
            print("🎬 Media browsing feature coming soon...")
        elif choice == "11":
            current_user = None
            print("✅ You have been logged out.")
        elif choice == "12":
            print("Goodbye!")
            break
        elif choice == "13" and user_id:
            subscription_cli.show_menu(user_id)
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()

