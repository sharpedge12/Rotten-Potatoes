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


def initialize_all_models(db_path: str = "data/app.db") -> bool:
    """Initialize all database models"""
    models = [
        (UserModel(db_path), "create_user_table"),
        (MediaModel(db_path), "create_media_table"),
        (ReviewModel(db_path), "create_review_table"),
        (MediaSubscribed(db_path), "create_media_subscription_table"),
        (Notify(db_path), "create_notification_table"),
    ]

    success = True
    for model, method_name in models:
        try:
            create_method = getattr(model, method_name)
            if not create_method():
                success = False
                print(f"Failed to create table for {model.__class__.__name__}")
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
        "Notify": "User notifications and alerts",
    }


def create_test_database(db_path: str = "test.db") -> bool:
    """Create a test database with all tables"""
    print(f"Creating test database: {db_path}")
    return initialize_all_models(db_path)


def reset_database(db_path: str = "data/app.db") -> bool:
    """Reset database by dropping and recreating all tables"""
    import os

    # Remove existing database file
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"Removed existing database: {db_path}")

    # Recreate all tables
    return initialize_all_models(db_path)
