"""
Base model class with common functionality
"""

import sqlite3
from typing import Optional


class BaseModel:
    """Base model class with common database operations"""

    def __init__(self, db_path: str = "data/app.db"):
        self.db_path = db_path

    def execute_query(self, query: str, params: tuple = ()) -> Optional[sqlite3.Cursor]:
        """Execute a database query"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(query, params)
                conn.commit()
                return cursor
        except Exception as e:
            print(f"Database error: {e}")
            return None

    def create_table(self, table_sql: str) -> bool:
        """Create a table from SQL string"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(table_sql)
                conn.commit()
                return True
        except Exception as e:
            print(f"Error creating table: {e}")
            return False
