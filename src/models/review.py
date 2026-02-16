"""
Review model and schema definition
"""

from .base import BaseModel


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
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (media_id) REFERENCES media(media_id) ON DELETE CASCADE
            )
        """

        if super().create_table(review_table_sql):
            self._create_indexes()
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
