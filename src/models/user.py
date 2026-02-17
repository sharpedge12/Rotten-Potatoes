"""
User model and schema definition
"""

from .base import BaseModel


class UserModel(BaseModel):
    """User model with schema definition and operations"""

    def create_user_table(self) -> bool:
        """Create users table"""
        user_table_sql = """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(50) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                salt VARCHAR(64) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT chk_username_length CHECK (LENGTH(username) >= 3)
            )
        """

        if super().create_table(user_table_sql):
            self._create_indexes()
            return True
        return False

    def _create_indexes(self):
        """Create indexes for users table"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)",
        ]

        for index_sql in indexes:
            self.execute_query(index_sql)
