"""
Notification model and schema definition
"""

from typing import Dict, List, Optional, Tuple

from .base import BaseModel
from .media_subscription import MediaSubscribed


class Notify(BaseModel):
    """Notification model for user media subscriptions and updates"""

    def create_notify_table(self) -> bool:
        """Create notifications table"""
        table_sql = """
        CREATE TABLE IF NOT EXISTS notify (
            notify_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            media_id INTEGER NOT NULL,
            review_id INTEGER,
            notification_type TEXT NOT NULL CHECK(notification_type IN ('new_review', 'rating_change', 'media_update', 'subscription')),
            message TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('read', 'unread')),
            created_on DATETIME DEFAULT CURRENT_TIMESTAMP,
            
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (media_id) REFERENCES media(media_id) ON DELETE CASCADE,
            FOREIGN KEY (review_id) REFERENCES reviews(review_id) ON DELETE SET NULL
        );
        """
        if super().create_table(table_sql):
            self._create_indexes()
            return True
        return False

    def _create_indexes(self) -> None:
        """Create indexes for notifications table"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_notify_user_id ON notify(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_notify_media_id ON notify(media_id)",
            "CREATE INDEX IF NOT EXISTS idx_notify_status ON notify(status)",
            "CREATE INDEX IF NOT EXISTS idx_notify_created_on ON notify(created_on)",
            "CREATE INDEX IF NOT EXISTS idx_notify_type ON notify(notification_type)",
        ]

        for index_sql in indexes:
            self.execute_query(index_sql)

    def create_notification(
        self,
        user_id: int,
        media_id: int,
        notification_type: str,
        message: str,
        review_id: int = None,
    ) -> Tuple[bool, str, int]:
        """
        Create a new notification

        Args:
            user_id (int): User ID to notify
            media_id (int): Related media ID
            notification_type (str): Type of notification ('new_review', 'rating_change', 'media_update', 'subscription')
            message (str): Notification message
            review_id (int, optional): Related review ID if applicable

        Returns:
            Tuple[bool, str, int]: (Success, Message, Notification ID)
        """
        valid_types = ["new_review", "rating_change", "media_update", "subscription"]
        if notification_type not in valid_types:
            return (
                False,
                f"Invalid notification type. Must be one of: {', '.join(valid_types)}",
                0,
            )

        try:
            cursor = self.execute_query(
                """INSERT INTO notify (user_id, media_id, review_id, notification_type, message, status) 
                   VALUES (?, ?, ?, ?, ?, 'unread')""",
                (user_id, media_id, review_id, notification_type, message),
            )

            if cursor and cursor.lastrowid:
                return True, "Notification created successfully", cursor.lastrowid
            else:
                return False, "Failed to create notification", 0

        except Exception as e:
            return False, f"Error creating notification: {str(e)}", 0

    def get_user_notifications(
        self, user_id: int, status: str = None, limit: int = 50, offset: int = 0
    ) -> List[Dict]:
        """
        Get notifications for a specific user

        Args:
            user_id (int): User ID
            status (str, optional): Filter by status ('read', 'unread', or None for all)
            limit (int): Maximum number of notifications to return
            offset (int): Offset for pagination

        Returns:
            List[Dict]: List of notifications
        """
        try:
            query = """
                SELECT n.*, m.media_name, m.media_type 
                FROM notify n
                JOIN media m ON n.media_id = m.media_id
                WHERE n.user_id = ?
            """
            params = [user_id]

            if status in ["read", "unread"]:
                query += " AND n.status = ?"
                params.append(status)

            query += " ORDER BY n.created_on DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor = self.execute_query(query, tuple(params))

            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception as e:
            print(f"Error getting notifications: {e}")
            return []

    def get_notification_by_id(
        self, notify_id: int, user_id: int = None
    ) -> Optional[Dict]:
        """
        Get a specific notification by ID

        Args:
            notify_id (int): Notification ID
            user_id (int, optional): User ID for security check

        Returns:
            Optional[Dict]: Notification data if found
        """
        try:
            if user_id:
                cursor = self.execute_query(
                    """SELECT n.*, m.media_name, m.media_type 
                       FROM notify n
                       JOIN media m ON n.media_id = m.media_id
                       WHERE n.notify_id = ? AND n.user_id = ?""",
                    (notify_id, user_id),
                )
            else:
                cursor = self.execute_query(
                    """SELECT n.*, m.media_name, m.media_type 
                       FROM notify n
                       JOIN media m ON n.media_id = m.media_id
                       WHERE n.notify_id = ?""",
                    (notify_id,),
                )

            if cursor:
                result = cursor.fetchone()
                return dict(result) if result else None
            return None
        except Exception:
            return None

    def mark_notification_as_read(
        self, notify_id: int, user_id: int
    ) -> Tuple[bool, str]:
        """
        Mark a notification as read

        Args:
            notify_id (int): Notification ID
            user_id (int): User ID for security check

        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        try:
            cursor = self.execute_query(
                "UPDATE notify SET status = 'read' WHERE notify_id = ? AND user_id = ?",
                (notify_id, user_id),
            )

            if cursor and cursor.rowcount > 0:
                return True, "Notification marked as read"
            else:
                return False, "Notification not found or already read"
        except Exception as e:
            return False, f"Error updating notification: {str(e)}"

    def mark_all_as_read(
        self, user_id: int, media_id: int = None
    ) -> Tuple[bool, str, int]:
        """
        Mark all notifications as read for a user

        Args:
            user_id (int): User ID
            media_id (int, optional): Limit to specific media

        Returns:
            Tuple[bool, str, int]: (Success, Message, Count of updated notifications)
        """
        try:
            if media_id:
                cursor = self.execute_query(
                    "UPDATE notify SET status = 'read' WHERE user_id = ? AND media_id = ? AND status = 'unread'",
                    (user_id, media_id),
                )
            else:
                cursor = self.execute_query(
                    "UPDATE notify SET status = 'read' WHERE user_id = ? AND status = 'unread'",
                    (user_id,),
                )

            if cursor:
                return True, "Notifications marked as read", cursor.rowcount
            else:
                return False, "Failed to update notifications", 0
        except Exception as e:
            return False, f"Error updating notifications: {str(e)}", 0

    def delete_notification(self, notify_id: int, user_id: int) -> Tuple[bool, str]:
        """
        Delete a notification

        Args:
            notify_id (int): Notification ID
            user_id (int): User ID for security check

        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        try:
            cursor = self.execute_query(
                "DELETE FROM notify WHERE notify_id = ? AND user_id = ?",
                (notify_id, user_id),
            )

            if cursor and cursor.rowcount > 0:
                return True, "Notification deleted successfully"
            else:
                return False, "Notification not found"
        except Exception as e:
            return False, f"Error deleting notification: {str(e)}"

    def delete_old_notifications(self, days: int = 30) -> int:
        """
        Delete notifications older than specified days

        Args:
            days (int): Age in days

        Returns:
            int: Number of deleted notifications
        """
        try:
            cursor = self.execute_query(
                "DELETE FROM notify WHERE created_on < datetime('now', ?)",
                (f"-{days} days",),
            )
            return cursor.rowcount if cursor else 0
        except Exception:
            return 0

    def get_unread_count(self, user_id: int) -> int:
        """
        Get count of unread notifications for a user

        Args:
            user_id (int): User ID

        Returns:
            int: Count of unread notifications
        """
        try:
            cursor = self.execute_query(
                "SELECT COUNT(*) as count FROM notify WHERE user_id = ? AND status = 'unread'",
                (user_id,),
            )

            if cursor:
                result = cursor.fetchone()
                return result["count"] if result else 0
            return 0
        except Exception:
            return 0

    def create_review_notification(
        self, media_id: int, review_id: int, reviewer_id: int
    ) -> int:
        """
        Create notifications for all subscribers when a new review is posted

        Args:
            media_id (int): Media ID that was reviewed
            review_id (int): Review ID
            reviewer_id (int): User ID who created the review

        Returns:
            int: Number of notifications created
        """
        try:
            # Get media details
            cursor = self.execute_query(
                "SELECT media_name FROM media WHERE media_id = ?", (media_id,)
            )

            if not cursor:
                return 0

            media = cursor.fetchone()
            if not media:
                return 0

            media_name = media["media_name"]

            # Get reviewer username
            cursor = self.execute_query(
                "SELECT username FROM users WHERE user_id = ?", (reviewer_id,)
            )

            if not cursor:
                return 0

            user = cursor.fetchone()
            if not user:
                return 0

            reviewer_name = user["username"]

            media_sub = MediaSubscribed(self.db_path)
            subscribers = media_sub.get_subscribers(media_id)

            # Create notification for each subscriber
            notification_count = 0
            message = f"{reviewer_name} posted a new review for {media_name}"

            for subscriber in subscribers:
                # Skip notifying the reviewer about their own review
                if subscriber["user_id"] == reviewer_id:
                    continue

                success, _, _ = self.create_notification(
                    subscriber["user_id"], media_id, "new_review", message, review_id
                )

                if success:
                    notification_count += 1

            return notification_count
        except Exception as e:
            print(f"Error creating review notifications: {e}")
            return 0

    def create_rating_change_notification(
        self, media_id: int, new_rating: float
    ) -> int:
        """
        Create notifications for all subscribers when media rating changes

        Args:
            media_id (int): Media ID
            new_rating (float): New average rating

        Returns:
            int: Number of notifications created
        """
        try:
            # Get media details
            cursor = self.execute_query(
                "SELECT media_name FROM media WHERE media_id = ?", (media_id,)
            )

            if not cursor:
                return 0

            media = cursor.fetchone()
            if not media:
                return 0

            media_name = media["media_name"]

            media_sub = MediaSubscribed(self.db_path)
            subscribers = media_sub.get_subscribers(media_id)

            # Create notification for each subscriber
            notification_count = 0
            message = f"{media_name} now has a new rating of {new_rating:.1f}/5.0"

            for subscriber in subscribers:
                success, _, _ = self.create_notification(
                    subscriber["user_id"], media_id, "rating_change", message
                )

                if success:
                    notification_count += 1

            return notification_count
        except Exception as e:
            print(f"Error creating rating change notifications: {e}")
            return 0

    def create_media_update_notification(
        self, media_id: int, update_message: str
    ) -> int:
        """
        Create notifications for all subscribers when media details are updated

        Args:
            media_id (int): Media ID
            update_message (str): Description of the update

        Returns:
            int: Number of notifications created
        """
        try:
            # Get media details
            cursor = self.execute_query(
                "SELECT media_name FROM media WHERE media_id = ?", (media_id,)
            )

            if not cursor:
                return 0

            media = cursor.fetchone()
            if not media:
                return 0

            media_name = media["media_name"]

            media_sub = MediaSubscribed(self.db_path)
            subscribers = media_sub.get_subscribers(media_id)

            # Create notification for each subscriber
            notification_count = 0
            message = f"{media_name} was updated: {update_message}"

            for subscriber in subscribers:
                success, _, _ = self.create_notification(
                    subscriber["user_id"], media_id, "media_update", message
                )

                if success:
                    notification_count += 1

            return notification_count
        except Exception as e:
            print(f"Error creating media update notifications: {e}")
            return 0

    def create_subscription_notification(
        self, user_id: int, media_id: int
    ) -> Tuple[bool, str, int]:
        """
        Create a notification when user subscribes to media

        Args:
            user_id (int): User ID
            media_id (int): Media ID

        Returns:
            Tuple[bool, str, int]: (Success, Message, Notification ID)
        """
        try:
            # Get media details
            cursor = self.execute_query(
                "SELECT media_name FROM media WHERE media_id = ?", (media_id,)
            )

            if not cursor:
                return False, "Media not found", 0

            media = cursor.fetchone()
            if not media:
                return False, "Media not found", 0

            media_name = media["media_name"]

            message = f"You are now subscribed to {media_name}. You will receive notifications about new reviews and updates."

            return self.create_notification(user_id, media_id, "subscription", message)
        except Exception as e:
            return False, f"Error creating subscription notification: {str(e)}", 0

    def get_notifications_by_user_and_media(
        self, user_id: int, media_id: int
    ) -> Optional[list[Dict]]:
        """
        Get all notifications by user_id and media_id

        Args:
            user_id (int): User ID
            media_id (int): Media ID

        Returns:
            Optional[list[Dict]]: List of notification data if found, else None
        """
        try:
            cursor = self.execute_query(
                """SELECT n.*, m.media_name, m.media_type 
                   FROM notify n
                   JOIN media m ON n.media_id = m.media_id
                   WHERE n.user_id = ? AND n.media_id = ?""",
                (user_id, media_id),
            )
            if cursor:
                results = cursor.fetchall()
                return [dict(row) for row in results] if results else None
            return None
        except Exception:
            return None
