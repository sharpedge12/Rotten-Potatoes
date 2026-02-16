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
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT chk_media_type CHECK (media_type IN ('movie', 'tv_show', 'documentary')),
                CONSTRAINT chk_release_year CHECK (release_year >= 1800 AND release_year <= 2030)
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
        ]

        for index_sql in indexes:
            self.execute_query(index_sql)
