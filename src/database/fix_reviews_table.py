#!/usr/bin/env python3
"""
Fix Reviews Table - Database Migration Script
This script adds the updated_at column and trigger to the reviews table
"""

import os
import sys

# Add project root to Python path
project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
sys.path.append(project_root)

from src.models.base import BaseModel

# Constants
DB_PATH = os.path.join(project_root, "data/my_app.db")


def fix_reviews_table(db_path=DB_PATH):
    """Add updated_at column and trigger to reviews table"""
    print(f"Fixing reviews table in database: {db_path}")

    model = BaseModel(db_path)

    # Check if updated_at column exists
    print("Checking if updated_at column exists...")
    cursor = model.execute_query("PRAGMA table_info(reviews)")

    if cursor:
        columns = [row["name"] for row in cursor.fetchall()]

        if "updated_at" not in columns:
            print("Adding updated_at column...")
            cursor = model.execute_query(
                "ALTER TABLE reviews ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
            )

            if cursor:
                print("✅ Added updated_at column")
            else:
                print("❌ Failed to add updated_at column")
        else:
            print("✅ updated_at column already exists")

    # Check if trigger exists
    print("Checking if update trigger exists...")
    cursor = model.execute_query(
        "SELECT name FROM sqlite_master WHERE type='trigger' AND name='update_review_timestamp'"
    )

    if not cursor or not cursor.fetchone():
        print("Creating update trigger...")
        trigger_sql = """
            CREATE TRIGGER IF NOT EXISTS update_review_timestamp 
            AFTER UPDATE ON reviews
            FOR EACH ROW
            BEGIN
                UPDATE reviews SET updated_at = CURRENT_TIMESTAMP WHERE review_id = NEW.review_id;
            END
        """

        cursor = model.execute_query(trigger_sql)

        if cursor:
            print("✅ Created update trigger")
        else:
            print("❌ Failed to create update trigger")
    else:
        print("✅ Update trigger already exists")

    # Update all existing reviews to set updated_at = created_at
    print("Updating existing reviews...")
    cursor = model.execute_query(
        "UPDATE reviews SET updated_at = created_at WHERE updated_at IS NULL"
    )

    if cursor:
        print(f"✅ Updated {cursor.rowcount} reviews")
    else:
        print("❌ Failed to update reviews")

    print("Reviews table fix completed")


def main():
    """Main entry point"""
    print("Reviews Table Fix Utility")
    print("-" * 50)

    fix_reviews_table()

    print("-" * 50)
    print("Done!")


if __name__ == "__main__":
    main()
