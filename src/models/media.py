"""
Media model and schema definition
"""

from .base import BaseModel


class MediaModel(BaseModel):
    """Media model with schema definition and operations"""

    def create_media_table(self) -> bool:
        """Create media table"""
        media_table_sql = """
            CREATE TABLE IF NOT EXISTS media (
                media_id INTEGER PRIMARY KEY AUTOINCREMENT,
                media_name VARCHAR(200) NOT NULL,
                media_type VARCHAR(50) NOT NULL,
                release_year INTEGER,
                average_rating DECIMAL(3,2) DEFAULT 0.00,
                total_reviews INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT chk_media_type CHECK (media_type IN ('movie', 'tv_show', 'documentary')),
                CONSTRAINT chk_release_year CHECK (release_year >= 1800 AND release_year <= 2030),
                CONSTRAINT chk_average_rating CHECK (average_rating >= 0.0 AND average_rating <= 5.0)
            )
        """

        if super().create_table(media_table_sql):
            self._create_indexes()
            return True
        return False

    def _create_indexes(self):
        """Create indexes for media table"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_media_name ON media(media_name)",
            "CREATE INDEX IF NOT EXISTS idx_media_type ON media(media_type)",
            "CREATE INDEX IF NOT EXISTS idx_media_year ON media(release_year)",
        ]

        for index_sql in indexes:
            self.execute_query(index_sql)

    def create_media(
        self,
        media_name: str,
        media_type: str,
        release_year: int = None,
    ) -> tuple[bool, str, int]:
        """Create a new media entry"""
        try:
            cursor = self.execute_query(
                """INSERT INTO media (media_name, media_type, release_year) 
                   VALUES (?, ?, ?)""",
                (media_name, media_type, release_year),
            )

            if cursor and cursor.lastrowid:
                return True, "Media created successfully", cursor.lastrowid
            else:
                return False, "Failed to create media", 0

        except Exception as e:
            return False, f"Error creating media: {str(e)}", 0

    def get_media_by_id(self, media_id: int) -> dict:
        """Get media by ID"""
        try:
            cursor = self.execute_query(
                "SELECT * FROM media WHERE media_id = ?", (media_id,)
            )

            if cursor:
                result = cursor.fetchone()
                return dict(result) if result else None
            return None
        except Exception:
            return None

    def search_media(self, query: str) -> list:
        """Search media by name"""
        try:
            cursor = self.execute_query(
                "SELECT * FROM media WHERE media_name LIKE ? ORDER BY media_name",
                (f"%{query}%",),
            )

            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception:
            return []

    def get_all_media(self, limit: int = 50) -> list:
        """Get all media with limit"""
        try:
            cursor = self.execute_query(
                "SELECT * FROM media ORDER BY created_at DESC LIMIT ?", (limit,)
            )

            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception:
            return []

    def update_media_rating(
        self, media_id: int, new_rating: float, review_count: int
    ) -> bool:
        """Update media average rating and review count"""
        try:
            cursor = self.execute_query(
                "UPDATE media SET average_rating = ?, total_reviews = ? WHERE media_id = ?",
                (new_rating, review_count, media_id),
            )
            return cursor is not None
        except Exception:
            return False

    def get_top_rated_media(self, n: int = 10) -> list:
        """
        Get the top n rated media items.

        Args:
            n (int): Number of top media to return.

        Returns:
            list: List of top rated media as dictionaries.
        """
        try:
            cursor = self.execute_query(
                """
                SELECT * FROM media
                WHERE total_reviews > 0
                ORDER BY average_rating DESC, total_reviews DESC, media_name ASC
                LIMIT ?
                """,
                (n,),
            )
            if cursor:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except Exception:
            return []
