"""
Review model and schema definition
"""

from .base import BaseModel


class MediaSubscribed(BaseModel):
    def create_media_subscribed_table(self):
        table_sql = """
        CREATE TABLE IF NOT EXISTS media_subscribed (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            media_id INTEGER NOT NULL,
            user_id TEXT NOT NULL,
            created_on DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (media_id) REFERENCES media(id)
        );
        """
        return super().create_table(table_sql)
