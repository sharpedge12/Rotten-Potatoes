"""
Media subscription model and schema definition
"""

from typing import Dict, List, Tuple

from .base import BaseModel


class MediaSubscribed(BaseModel):
    """Media subscription model for user subscriptions to media"""

    def create_media_subscription_table(self) -> bool:
        """Create media subscription table"""
        table_sql = """
        CREATE TABLE IF NOT EXISTS media_subscribed (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            media_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_on DATETIME DEFAULT CURRENT_TIMESTAMP,
            
            FOREIGN KEY (media_id) REFERENCES media(media_id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
            UNIQUE(user_id, media_id)
        );
        """
        if super().create_table(table_sql):
            self._create_indexes()
            return True
        return False

    def _create_indexes(self) -> None:
        """Create indexes for media subscription table"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_media_subscribed_user_id ON media_subscribed(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_media_subscribed_media_id ON media_subscribed(media_id)",
        ]

        for index_sql in indexes:
            self.execute_query(index_sql)

    def subscribe_to_media(self, user_id: int, media_id: int) -> Tuple[bool, str]:
        """
        Subscribe a user to a media

        Args:
            user_id (int): User ID
            media_id (int): Media ID

        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        try:
            cursor = self.execute_query(
                "SELECT 1 FROM media WHERE media_id = ?", (media_id,)
            )

            if not cursor or not cursor.fetchone():
                return False, "Media not found"

            # Check if already subscribed
            if self.is_subscribed(user_id, media_id):
                return True, "Already subscribed to this media"

            # Create subscription
            cursor = self.execute_query(
                "INSERT INTO media_subscribed (user_id, media_id) VALUES (?, ?)",
                (user_id, media_id),
            )

            if cursor and cursor.lastrowid:
                # Create notification for the subscription
                try:
                    from .notify import Notify

                    notify = Notify(self.db_path)
                    notify.create_subscription_notification(user_id, media_id)
                except Exception as e:
                    print(f"Warning: Could not create subscription notification: {e}")

                return True, "Successfully subscribed to media"
            else:
                return False, "Failed to subscribe to media"

        except Exception as e:
            if "UNIQUE constraint failed" in str(e):
                return True, "Already subscribed to this media"
            return False, f"Error subscribing to media: {str(e)}"

    def unsubscribe_from_media(self, user_id: int, media_id: int) -> Tuple[bool, str]:
        """
        Unsubscribe a user from a media

        Args:
            user_id (int): User ID
            media_id (int): Media ID

        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        try:
            cursor = self.execute_query(
                "DELETE FROM media_subscribed WHERE user_id = ? AND media_id = ?",
                (user_id, media_id),
            )

            if cursor and cursor.rowcount > 0:
                return True, "Successfully unsubscribed from media"
            else:
                return False, "Not subscribed to this media"

        except Exception as e:
            return False, f"Error unsubscribing from media: {str(e)}"

    def is_subscribed(self, user_id: int, media_id: int) -> bool:
        """
        Check if a user is subscribed to a media

        Args:
            user_id (int): User ID
            media_id (int): Media ID

        Returns:
            bool: True if subscribed, False otherwise
        """
        try:
            cursor = self.execute_query(
                "SELECT 1 FROM media_subscribed WHERE user_id = ? AND media_id = ?",
                (user_id, media_id),
            )

            return cursor and cursor.fetchone() is not None
        except Exception:
            return False

    def get_user_subscriptions(self, user_id: int) -> List[Dict]:
        """
        Get all media subscriptions for a user

        Args:
            user_id (int): User ID

        Returns:
            List[Dict]: List of subscribed media with details
        """
        try:
            cursor = self.execute_query(
                """SELECT ms.*, m.media_name, m.media_type, m.release_year, m.average_rating
                   FROM media_subscribed ms
                   JOIN media m ON ms.media_id = m.media_id
                   WHERE ms.user_id = ?
                   ORDER BY ms.created_on DESC""",
                (user_id,),
            )

            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception:
            return []

    def get_subscribers(self, media_id: int) -> List[Dict]:
        """
        Get all subscribers for a media

        Args:
            media_id (int): Media ID

        Returns:
            List[Dict]: List of subscribers with details
        """
        try:
            cursor = self.execute_query(
                """SELECT ms.*, u.username
                   FROM media_subscribed ms
                   JOIN users u ON ms.user_id = u.user_id
                   WHERE ms.media_id = ?
                   ORDER BY ms.created_on DESC""",
                (media_id,),
            )

            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception:
            return []

    def get_subscription_count(self, media_id: int) -> int:
        """
        Get the number of subscribers for a media

        Args:
            media_id (int): Media ID

        Returns:
            int: Number of subscribers
        """
        try:
            cursor = self.execute_query(
                "SELECT COUNT(*) as count FROM media_subscribed WHERE media_id = ?",
                (media_id,),
            )

            if cursor:
                result = cursor.fetchone()
                return result["count"] if result else 0
            return 0
        except Exception:
            return 0

    def get_user_subscription_count(self, user_id: int) -> int:
        """
        Get the number of media a user is subscribed to

        Args:
            user_id (int): User ID

        Returns:
            int: Number of subscriptions
        """
        try:
            cursor = self.execute_query(
                "SELECT COUNT(*) as count FROM media_subscribed WHERE user_id = ?",
                (user_id,),
            )

            if cursor:
                result = cursor.fetchone()
                return result["count"] if result else 0
            return 0
        except Exception:
            return 0

