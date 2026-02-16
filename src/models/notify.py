"""
Review model and schema definition
"""

from .base import BaseModel


class Notify(BaseModel):
    def create_notify_table(self):
        table_sql = """
        CREATE TABLE IF NOT EXISTS notify (
            notify_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            media_id INTEGER NOT NULL,
            review_id INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('read', 'unread')),
            created_on DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (media_id) REFERENCES media(id),
            FOREIGN KEY (review_id) REFERENCES reviews(id)
        );
        """
        return super().create_table(table_sql)
