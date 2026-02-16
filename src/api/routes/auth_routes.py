"""
User Authentication Module
Provides functions for user creation and sign-in functionality using UserModel
"""

import hashlib
import uuid
from typing import Dict, Optional, Tuple

from ...models.user import UserModel


class UserAuth:
    """User authentication class with database management using UserModel"""

    def __init__(self, db_path: str = "../../../data/app.db"):
        """Initialize the authentication system with database path"""
        self.db_path = db_path
        self.user_model = UserModel(db_path)
        self._init_database()

    def _init_database(self):
        """Initialize the database and create users table if it doesn't exist"""
        self.user_model.create_user_table()

    def _hash_password(self, password: str, salt: str) -> str:
        """Hash password with salt using SHA-256"""
        return hashlib.sha256((password + salt).encode()).hexdigest()

    def _generate_salt(self) -> str:
        """Generate a random salt for password hashing"""
        return uuid.uuid4().hex

    def create_user(self, username: str, password: str) -> Tuple[bool, str]:
        """
        Create a new user account

        Args:
            username (str): Username for the new account
            password (str): Password for the new account

        Returns:
            Tuple[bool, str]: (Success status, Message)
        """
        if not username or not password:
            return False, "Username and password cannot be empty"

        if len(username) < 3:
            return False, "Username must be at least 3 characters long"

        if len(password) < 6:
            return False, "Password must be at least 6 characters long"

        # Check if user already exists
        if self.user_exists(username):
            return False, "Username already exists"

        salt = self._generate_salt()
        password_hash = self._hash_password(password, salt)

        try:
            cursor = self.user_model.execute_query(
                "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
                (username, password_hash, salt),
            )

            if cursor and cursor.lastrowid:
                return True, "User created successfully"
            else:
                return False, "Failed to create user"

        except Exception as e:
            return False, f"Error creating user: {str(e)}"

    def sign_in(self, username: str, password: str) -> Tuple[bool, str]:
        """
        Authenticate user sign-in

        Args:
            username (str): Username to authenticate
            password (str): Password to verify

        Returns:
            Tuple[bool, str]: (Success status, Message)
        """
        if not username or not password:
            return False, "Username and password cannot be empty"

        try:
            cursor = self.user_model.execute_query(
                "SELECT password_hash, salt FROM users WHERE username = ?", (username,)
            )

            if not cursor:
                return False, "Database error occurred"

            result = cursor.fetchone()

            if not result:
                return False, "Invalid username or password"

            stored_hash = result["password_hash"]
            salt = result["salt"]
            input_hash = self._hash_password(password, salt)

            if input_hash == stored_hash:
                return True, "Authentication successful"
            else:
                return False, "Invalid username or password"

        except Exception as e:
            return False, f"Error during authentication: {str(e)}"

    def user_exists(self, username: str) -> bool:
        """
        Check if a user exists in the database

        Args:
            username (str): Username to check

        Returns:
            bool: True if user exists, False otherwise
        """
        try:
            cursor = self.user_model.execute_query(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            )
            return (cursor and cursor.fetchone()) is not None
        except Exception:
            return False

    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """
        Get user information by username

        Args:
            username (str): Username to search for

        Returns:
            Optional[Dict]: User data if found, None otherwise
        """
        try:
            cursor = self.user_model.execute_query(
                "SELECT user_id, username FROM users WHERE username = ?", (username,)
            )

            if cursor:
                result = cursor.fetchone()
                if result:
                    return {
                        "user_id": result["user_id"],
                        "username": result["username"],
                    }
            return None
        except Exception:
            return None

    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """
        Get user information by user ID

        Args:
            user_id (int): User ID to search for

        Returns:
            Optional[Dict]: User data if found, None otherwise
        """
        try:
            cursor = self.user_model.execute_query(
                "SELECT user_id, username FROM users WHERE user_id = ?", (user_id,)
            )

            if cursor:
                result = cursor.fetchone()
                if result:
                    return {
                        "user_id": result["user_id"],
                        "username": result["username"],
                    }
            return None
        except Exception:
            return None

    def get_user_count(self) -> int:
        """
        Get the total number of users in the database

        Returns:
            int: Number of users
        """
        try:
            cursor = self.user_model.execute_query(
                "SELECT COUNT(*) as count FROM users"
            )
            if cursor:
                result = cursor.fetchone()
                return result["count"] if result else 0
            return 0
        except Exception:
            return 0

    def delete_user(self, username: str) -> Tuple[bool, str]:
        """
        Delete a user from the database

        Args:
            username (str): Username to delete

        Returns:
            Tuple[bool, str]: (Success status, Message)
        """
        try:
            cursor = self.user_model.execute_query(
                "DELETE FROM users WHERE username = ?", (username,)
            )

            if cursor and cursor.rowcount > 0:
                return True, "User deleted successfully"
            else:
                return False, "User not found"
        except Exception as e:
            return False, f"Error deleting user: {str(e)}"

    def change_password(
        self, username: str, old_password: str, new_password: str
    ) -> Tuple[bool, str]:
        """
        Change user password

        Args:
            username (str): Username
            old_password (str): Current password
            new_password (str): New password

        Returns:
            Tuple[bool, str]: (Success status, Message)
        """
        # Verify current password
        auth_success, auth_message = self.sign_in(username, old_password)
        if not auth_success:
            return False, "Current password is incorrect"

        if len(new_password) < 6:
            return False, "New password must be at least 6 characters long"

        # Generate new salt and hash
        salt = self._generate_salt()
        password_hash = self._hash_password(new_password, salt)

        try:
            cursor = self.user_model.execute_query(
                "UPDATE users SET password_hash = ?, salt = ? WHERE username = ?",
                (password_hash, salt, username),
            )

            if cursor and cursor.rowcount > 0:
                return True, "Password changed successfully"
            else:
                return False, "Failed to update password"

        except Exception as e:
            return False, f"Error changing password: {str(e)}"

    def authenticate_and_get_user(
        self, username: str, password: str
    ) -> Tuple[bool, str, Optional[Dict]]:
        """
        Authenticate user and return user data if successful

        Args:
            username (str): Username to authenticate
            password (str): Password to verify

        Returns:
            Tuple[bool, str, Optional[Dict]]: (Success status, Message, User data)
        """
        auth_success, auth_message = self.sign_in(username, password)

        if auth_success:
            user_data = self.get_user_by_username(username)
            return True, auth_message, user_data
        else:
            return False, auth_message, None


# Convenience functions for direct import
def create_user(
    username: str, password: str, db_path: str = "data/app.db"
) -> Tuple[bool, str]:
    """Convenience function to create a user"""
    auth = UserAuth(db_path)
    return auth.create_user(username, password)


def sign_in(
    username: str, password: str, db_path: str = "data/app.db"
) -> Tuple[bool, str]:
    """Convenience function to sign in a user"""
    auth = UserAuth(db_path)
    return auth.sign_in(username, password)


def user_exists(username: str, db_path: str = "data/app.db") -> bool:
    """Convenience function to check if user exists"""
    auth = UserAuth(db_path)
    return auth.user_exists(username)


def get_user_by_username(username: str, db_path: str = "data/app.db") -> Optional[Dict]:
    """Convenience function to get user by username"""
    auth = UserAuth(db_path)
    return auth.get_user_by_username(username)


def authenticate_and_get_user(
    username: str, password: str, db_path: str = "data/app.db"
) -> Tuple[bool, str, Optional[Dict]]:
    """Convenience function to authenticate and get user data"""
    auth = UserAuth(db_path)
    return auth.authenticate_and_get_user(username, password)
