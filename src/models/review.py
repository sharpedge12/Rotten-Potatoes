"""
Review model and schema definition
"""

from typing import Dict, List, Optional, Tuple

from .base import BaseModel
from .media import MediaModel


class ReviewModel(BaseModel):
    """Review model with schema definition and operations"""

    def create_review_table(self) -> bool:
        """Create reviews table"""
        review_table_sql = """
            CREATE TABLE IF NOT EXISTS reviews (
                review_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                media_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                review_text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (media_id) REFERENCES media(media_id) ON DELETE CASCADE,
                UNIQUE(user_id, media_id)
            )
        """

        if super().create_table(review_table_sql):
            self._create_indexes()
            self._create_triggers()
            return True
        return False

    def _create_indexes(self):
        """Create indexes for reviews table"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_reviews_user_id ON reviews(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_reviews_media_id ON reviews(media_id)",
            "CREATE INDEX IF NOT EXISTS idx_reviews_rating ON reviews(rating)",
            "CREATE INDEX IF NOT EXISTS idx_reviews_created_at ON reviews(created_at)",
        ]

        for index_sql in indexes:
            self.execute_query(index_sql)

    def _create_triggers(self):
        """Create triggers for automatic timestamp updates"""
        trigger_sql = """
            CREATE TRIGGER IF NOT EXISTS update_review_timestamp 
            AFTER UPDATE ON reviews
            FOR EACH ROW
            BEGIN
                UPDATE reviews SET updated_at = CURRENT_TIMESTAMP WHERE review_id = NEW.review_id;
            END
        """
        self.execute_query(trigger_sql)

    def create_review(
        self, user_id: int, media_id: int, rating: int, review_text: str
    ) -> Tuple[bool, str, int]:
        """Create a new review"""
        if not (1 <= rating <= 5):
            return False, "Rating must be between 1 and 5", 0

        if not review_text.strip():
            return False, "Review text cannot be empty", 0

        try:
            cursor = self.execute_query(
                """INSERT INTO reviews (user_id, media_id, rating, review_text) 
                   VALUES (?, ?, ?, ?)""",
                (user_id, media_id, rating, review_text.strip()),
            )

            if cursor and cursor.lastrowid:
                # Update media average rating
                self._update_media_rating(media_id)
                return True, "Review created successfully", cursor.lastrowid
            else:
                return False, "Failed to create review", 0

        except Exception as e:
            if "UNIQUE constraint failed" in str(e):
                return (
                    False,
                    "You have already reviewed this media. Use update instead.",
                    0,
                )
            return False, f"Error creating review: {str(e)}", 0

    def get_review_by_id(self, review_id: int, user_id: int = None) -> Optional[Dict]:
        """Get review by ID with optional user verification"""
        try:
            if user_id:
                cursor = self.execute_query(
                    """SELECT r.*, u.username, m.media_name, m.media_type 
                       FROM reviews r 
                       JOIN users u ON r.user_id = u.user_id 
                       JOIN media m ON r.media_id = m.media_id 
                       WHERE r.review_id = ? AND r.user_id = ?""",
                    (review_id, user_id),
                )
            else:
                cursor = self.execute_query(
                    """SELECT r.*, u.username, m.media_name, m.media_type 
                       FROM reviews r 
                       JOIN users u ON r.user_id = u.user_id 
                       JOIN media m ON r.media_id = m.media_id 
                       WHERE r.review_id = ?""",
                    (review_id,),
                )

            if cursor:
                result = cursor.fetchone()
                return dict(result) if result else None
            return None
        except Exception:
            return None

    def get_reviews_by_media(self, media_id: int, limit: int = 50) -> List[Dict]:
        """Get all reviews for a specific media"""
        try:
            cursor = self.execute_query(
                """SELECT r.*, u.username, m.media_name, m.media_type 
                   FROM reviews r 
                   JOIN users u ON r.user_id = u.user_id 
                   JOIN media m ON r.media_id = m.media_id 
                   WHERE r.media_id = ? 
                   ORDER BY r.created_at DESC LIMIT ?""",
                (media_id, limit),
            )

            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception:
            return []

    def get_reviews_by_user(self, user_id: int, limit: int = 50) -> List[Dict]:
        """Get all reviews by a specific user"""
        try:
            cursor = self.execute_query(
                """SELECT r.*, u.username, m.media_name, m.media_type 
                   FROM reviews r 
                   JOIN users u ON r.user_id = u.user_id 
                   JOIN media m ON r.media_id = m.media_id 
                   WHERE r.user_id = ? 
                   ORDER BY r.created_at DESC LIMIT ?""",
                (user_id, limit),
            )

            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception:
            return []

    def update_review(
        self, review_id: int, user_id: int, rating: int = None, review_text: str = None
    ) -> Tuple[bool, str]:
        """Update an existing review"""
        if rating is not None and not (1 <= rating <= 5):
            return False, "Rating must be between 1 and 5"

        if review_text is not None and not review_text.strip():
            return False, "Review text cannot be empty"

        # Check if review exists and belongs to user
        existing_review = self.get_review_by_id(review_id, user_id)
        if not existing_review:
            return False, "Review not found or access denied"

        try:
            # Build update query dynamically
            updates = []
            params = []

            if rating is not None:
                updates.append("rating = ?")
                params.append(rating)

            if review_text is not None:
                updates.append("review_text = ?")
                params.append(review_text.strip())

            if not updates:
                return False, "No updates provided"

            params.append(review_id)
            params.append(user_id)

            cursor = self.execute_query(
                f"UPDATE reviews SET {', '.join(updates)} WHERE review_id = ? AND user_id = ?",
                tuple(params),
            )

            if cursor and cursor.rowcount > 0:
                # Update media average rating if rating changed
                if rating is not None:
                    self._update_media_rating(existing_review["media_id"])
                return True, "Review updated successfully"
            else:
                return False, "Failed to update review"

        except Exception as e:
            return False, f"Error updating review: {str(e)}"

    def delete_review(self, review_id: int, user_id: int = None) -> Tuple[bool, str]:
        """Delete a review"""
        try:
            # Get review info before deletion for media rating update
            review_info = self.get_review_by_id(review_id, user_id)
            if not review_info:
                return False, "Review not found or access denied"

            if user_id:
                cursor = self.execute_query(
                    "DELETE FROM reviews WHERE review_id = ? AND user_id = ?",
                    (review_id, user_id),
                )
            else:
                cursor = self.execute_query(
                    "DELETE FROM reviews WHERE review_id = ?", (review_id,)
                )

            if cursor and cursor.rowcount > 0:
                # Update media average rating
                self._update_media_rating(review_info["media_id"])
                return True, "Review deleted successfully"
            else:
                return False, "Review not found"
        except Exception as e:
            return False, f"Error deleting review: {str(e)}"

    def bulk_create_reviews(
        self, reviews_data: List[Dict]
    ) -> Tuple[bool, str, List[int]]:
        """
        Create multiple reviews in bulk

        Args:
            reviews_data: List of dicts with keys: user_id, media_id, rating, review_text

        Returns:
            Tuple[bool, str, List[int]]: (Success, Message, List of created review IDs)
        """
        if not reviews_data:
            return False, "No review data provided", []

        created_ids = []
        failed_reviews = []

        for i, review_data in enumerate(reviews_data):
            try:
                # Validate required fields
                required_fields = ["user_id", "media_id", "rating", "review_text"]
                if not all(field in review_data for field in required_fields):
                    failed_reviews.append(f"Review {i + 1}: Missing required fields")
                    continue

                # Validate rating
                if not (1 <= review_data["rating"] <= 5):
                    failed_reviews.append(f"Review {i + 1}: Invalid rating")
                    continue

                # Validate review text
                if not review_data["review_text"].strip():
                    failed_reviews.append(f"Review {i + 1}: Empty review text")
                    continue

                # Create review
                success, message, review_id = self.create_review(
                    review_data["user_id"],
                    review_data["media_id"],
                    review_data["rating"],
                    review_data["review_text"],
                )

                if success:
                    created_ids.append(review_id)
                else:
                    failed_reviews.append(f"Review {i + 1}: {message}")

            except Exception as e:
                failed_reviews.append(f"Review {i + 1}: {str(e)}")

        # Prepare result message
        total_reviews = len(reviews_data)
        successful_reviews = len(created_ids)
        failed_count = len(failed_reviews)

        if successful_reviews == total_reviews:
            return (
                True,
                f"All {successful_reviews} reviews created successfully",
                created_ids,
            )
        elif successful_reviews > 0:
            message = (
                f"{successful_reviews}/{total_reviews} reviews created successfully"
            )
            if failed_reviews:
                message += "\nFailed reviews:\n" + "\n".join(failed_reviews)
            return True, message, created_ids
        else:
            message = "Failed to create any reviews"
            if failed_reviews:
                message += "\nErrors:\n" + "\n".join(failed_reviews)
            return False, message, []

    def search_reviews(self, query: str, user_id: int = None) -> List[Dict]:
        """Search reviews by text content"""
        try:
            if user_id:
                cursor = self.execute_query(
                    """SELECT r.*, u.username, m.media_name, m.media_type 
                       FROM reviews r 
                       JOIN users u ON r.user_id = u.user_id 
                       JOIN media m ON r.media_id = m.media_id 
                       WHERE r.user_id = ? AND (r.review_text LIKE ? OR m.media_name LIKE ?)
                       ORDER BY r.created_at DESC""",
                    (user_id, f"%{query}%", f"%{query}%"),
                )
            else:
                cursor = self.execute_query(
                    """SELECT r.*, u.username, m.media_name, m.media_type 
                       FROM reviews r 
                       JOIN users u ON r.user_id = u.user_id 
                       JOIN media m ON r.media_id = m.media_id 
                       WHERE r.review_text LIKE ? OR m.media_name LIKE ?
                       ORDER BY r.created_at DESC""",
                    (f"%{query}%", f"%{query}%"),
                )

            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception:
            return []

    def get_review_stats(self, user_id: int = None) -> Dict:
        """Get review statistics"""
        try:
            if user_id:
                # User-specific stats
                cursor = self.execute_query(
                    """SELECT 
                       COUNT(*) as total_reviews,
                       AVG(rating) as avg_rating,
                       MIN(rating) as min_rating,
                       MAX(rating) as max_rating,
                       COUNT(DISTINCT media_id) as unique_media
                       FROM reviews WHERE user_id = ?""",
                    (user_id,),
                )
            else:
                # Global stats
                cursor = self.execute_query(
                    """SELECT 
                       COUNT(*) as total_reviews,
                       AVG(rating) as avg_rating,
                       MIN(rating) as min_rating,
                       MAX(rating) as max_rating,
                       COUNT(DISTINCT user_id) as unique_users,
                       COUNT(DISTINCT media_id) as unique_media
                       FROM reviews"""
                )

            if cursor:
                result = cursor.fetchone()
                return dict(result) if result else {}
            return {}
        except Exception:
            return {}

    def _update_media_rating(self, media_id: int):
        """Update media average rating and review count"""
        try:
            # Calculate new average rating and count
            cursor = self.execute_query(
                "SELECT AVG(rating) as avg_rating, COUNT(*) as review_count FROM reviews WHERE media_id = ?",
                (media_id,),
            )

            if cursor:
                result = cursor.fetchone()
                if result:
                    avg_rating = (
                        round(result["avg_rating"], 2) if result["avg_rating"] else 0.0
                    )
                    review_count = result["review_count"]

                    media_model = MediaModel(self.db_path)
                    media_model.update_media_rating(media_id, avg_rating, review_count)
        except Exception as e:
            print(f"Error updating media rating: {e}")
