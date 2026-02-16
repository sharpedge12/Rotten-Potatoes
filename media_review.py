APP_NAME = "Rotten Potatoes"
APP_VERSION = "0.0.1"
from src.api.routes.auth_routes import UserAuth

# TODO
# --list = list all media
# --review = all review for a media id
# --bulk-review = add multiple reviews
# --search = search a title
# --top-rated = get top rated shows
# --recommend = get recommendations (idk based on what)


def main():
    """Main entry point for the program"""
    print(f"Welcome to {APP_NAME} v{APP_VERSION}")
    print("-" * 40)
    auth = UserAuth("data/my_app.db")
    success, message = auth.create_user("john_doe", "secure123")
    print(f"Create user: {message}")

    # Sign in
    success, message = auth.sign_in("john_doe", "secure123")
    print(f"Sign in: {message}")

    # Get user data
    user_data = auth.get_user_by_username("john_doe")
    if user_data:
        print(f"User ID: {user_data['user_id']}, Username: {user_data['username']}")

    # Authenticate and get user in one call
    success, message, user_data = auth.authenticate_and_get_user(
        "john_doe", "secure123"
    )
    if success:
        print(f"Authenticated user: {user_data}")

    # Change password
    success, message = auth.change_password("john_doe", "secure123", "newsecure456")
    print(f"Password change: {message}")

    # Check user count
    count = auth.get_user_count()
    print(f"Total users: {count}")


if __name__ == "__main__":
    main()
