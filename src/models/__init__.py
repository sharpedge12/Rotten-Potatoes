"""
Models package initialization
"""

from .base import BaseModel
from .media import MediaModel
from .media_subscription import MediaSubscribed
from .notify import Notify
from .review import ReviewModel
from .user import UserModel

__all__ = [
    "BaseModel",
    "MediaModel",
    "MediaSubscribed",
    "Notify",
    "ReviewModel",
    "UserModel",
]


def initialize_all_models(db_path: str = "data/my_app.db") -> bool:
    """Initialize all database models"""
    models = [
        (UserModel(db_path), "create_user_table"),
        (MediaModel(db_path), "create_media_table"),
        (ReviewModel(db_path), "create_review_table"),
        (MediaSubscribed(db_path), "create_media_subscription_table"),
        (Notify(db_path), "create_notify_table"),
    ]

    success = True
    for model, method_name in models:
        try:
            create_method = getattr(model, method_name)
            if not create_method():
                success = False
                print(f"Failed to create table for {model.__class__.__name__}")
            else:
                print(f"✅ {model.__class__.__name__} initialized")
        except AttributeError:
            success = False
            print(f"Method {method_name} not found in {model.__class__.__name__}")
        except Exception as e:
            success = False
            print(f"Error creating table for {model.__class__.__name__}: {str(e)}")

    if success:
        print("All database models initialized successfully!")

    return success


def get_model_info() -> dict:
    """Get information about all available models"""
    return {
        "BaseModel": "Base class for all database models",
        "UserModel": "User authentication and profile management",
        "MediaModel": "Movies, TV shows, and other media content",
        "ReviewModel": "User reviews and ratings for media",
        "MediaSubscribed": "User subscriptions to media content",
        "Notify": "Notification system for media updates and reviews",
    }


def create_test_database(db_path: str = "tests/test.db") -> bool:
    """Create a test database with all tables"""
    import os

    # Ensure tests directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    print(f"Creating test database: {db_path}")
    return initialize_all_models(db_path)


def reset_database(db_path: str = "data/my_app.db") -> bool:
    """Reset database by dropping and recreating all tables"""
    import os

    # Remove existing database file
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"Removed existing database: {db_path}")

    # Ensure data directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    # Recreate all tables
    return initialize_all_models(db_path)


def check_database_integrity(db_path: str = "data/my_app.db") -> bool:
    """Check database integrity and report issues"""
    try:
        from sqlite3 import connect

        print(f"Checking database integrity for: {db_path}")

        with connect(db_path) as conn:
            # Run integrity check
            cursor = conn.execute("PRAGMA integrity_check")
            result = cursor.fetchone()

            if result and result[0] == "ok":
                print("✅ Database integrity check passed")

                # Check for all required tables
                tables = [
                    "users",
                    "media",
                    "reviews",
                    "media_subscribed",
                    "notify",
                ]

                missing_tables = []
                for table in tables:
                    cursor = conn.execute(
                        f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'"
                    )
                    if not cursor.fetchone():
                        missing_tables.append(table)

                if missing_tables:
                    print(f"❌ Missing tables: {', '.join(missing_tables)}")
                    return False
                else:
                    print("✅ All required tables exist")
                    return True
            else:
                print(f"❌ Database integrity check failed: {result}")
                return False
    except Exception as e:
        print(f"❌ Error checking database integrity: {e}")
        return False
