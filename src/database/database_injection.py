#!/usr/bin/env python3
"""
Rotten Potatoes - Dummy Media Data Generator
This script adds 50 realistic dummy media entries to the database
"""

import os
import random
import sys

# Add project root to Python path
project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
sys.path.append(project_root)

from src.models.media import MediaModel

# Constants
APP_NAME = "Rotten Potatoes"
APP_VERSION = "0.0.1"
DB_PATH = os.path.join(project_root, "data/my_app.db")

# Movie data
MOVIES = [
    {"name": "The Shawshank Redemption", "type": "movie", "year": 1994},
    {"name": "The Godfather", "type": "movie", "year": 1972},
    {"name": "The Dark Knight", "type": "movie", "year": 2008},
    {"name": "The Godfather Part II", "type": "movie", "year": 1974},
    {"name": "12 Angry Men", "type": "movie", "year": 1957},
    {"name": "Schindler's List", "type": "movie", "year": 1993},
    {
        "name": "The Lord of the Rings: The Return of the King",
        "type": "movie",
        "year": 2003,
    },
    {"name": "Pulp Fiction", "type": "movie", "year": 1994},
    {
        "name": "The Lord of the Rings: The Fellowship of the Ring",
        "type": "movie",
        "year": 2001,
    },
    {"name": "The Good, the Bad and the Ugly", "type": "movie", "year": 1966},
    {"name": "Forrest Gump", "type": "movie", "year": 1994},
    {"name": "Fight Club", "type": "movie", "year": 1999},
    {"name": "Inception", "type": "movie", "year": 2010},
    {"name": "The Lord of the Rings: The Two Towers", "type": "movie", "year": 2002},
    {
        "name": "Star Wars: Episode V - The Empire Strikes Back",
        "type": "movie",
        "year": 1980,
    },
    {"name": "The Matrix", "type": "movie", "year": 1999},
    {"name": "Goodfellas", "type": "movie", "year": 1990},
    {"name": "One Flew Over the Cuckoo's Nest", "type": "movie", "year": 1975},
    {"name": "Seven Samurai", "type": "movie", "year": 1954},
    {"name": "Se7en", "type": "movie", "year": 1995},
    {"name": "City of God", "type": "movie", "year": 2002},
    {"name": "The Silence of the Lambs", "type": "movie", "year": 1991},
    {"name": "It's a Wonderful Life", "type": "movie", "year": 1946},
    {"name": "Life Is Beautiful", "type": "movie", "year": 1997},
    {"name": "Spirited Away", "type": "movie", "year": 2001},
    {"name": "Saving Private Ryan", "type": "movie", "year": 1998},
    {"name": "The Green Mile", "type": "movie", "year": 1999},
    {"name": "Interstellar", "type": "movie", "year": 2014},
    {"name": "Parasite", "type": "movie", "year": 2019},
    {"name": "Oppenheimer", "type": "movie", "year": 2023},
]

# TV Shows data
TV_SHOWS = [
    {"name": "Breaking Bad", "type": "tv_show", "year": 2008},
    {"name": "Game of Thrones", "type": "tv_show", "year": 2011},
    {"name": "The Wire", "type": "tv_show", "year": 2002},
    {"name": "Rick and Morty", "type": "tv_show", "year": 2013},
    {"name": "The Sopranos", "type": "tv_show", "year": 1999},
    {"name": "Band of Brothers", "type": "tv_show", "year": 2001},
    {"name": "Chernobyl", "type": "tv_show", "year": 2019},
    {"name": "The Office", "type": "tv_show", "year": 2005},
    {"name": "Stranger Things", "type": "tv_show", "year": 2016},
    {"name": "Friends", "type": "tv_show", "year": 1994},
    {"name": "True Detective", "type": "tv_show", "year": 2014},
    {"name": "Sherlock", "type": "tv_show", "year": 2010},
    {"name": "The Mandalorian", "type": "tv_show", "year": 2019},
    {"name": "Westworld", "type": "tv_show", "year": 2016},
    {"name": "Fargo", "type": "tv_show", "year": 2014},
]

# Documentaries data
DOCUMENTARIES = [
    {"name": "Planet Earth", "type": "documentary", "year": 2006},
    {"name": "Blue Planet II", "type": "documentary", "year": 2017},
    {"name": "Cosmos: A Spacetime Odyssey", "type": "documentary", "year": 2014},
    {"name": "The Last Dance", "type": "documentary", "year": 2020},
    {"name": "Making a Murderer", "type": "documentary", "year": 2015},
    {"name": "Our Planet", "type": "documentary", "year": 2019},
    {"name": "The Social Dilemma", "type": "documentary", "year": 2020},
    {"name": "Free Solo", "type": "documentary", "year": 2018},
    {"name": "Tiger King", "type": "documentary", "year": 2020},
    {"name": "13th", "type": "documentary", "year": 2016},
]


def print_header(title):
    """Print a section header"""
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70)


def print_success(message):
    """Print a success message"""
    print(f"✅ {message}")


def print_error(message):
    """Print an error message"""
    print(f"❌ {message}")


def print_info(message):
    """Print an info message"""
    print(f"ℹ️ {message}")


def add_dummy_media():
    """Add dummy media data to the database"""
    print_header("ADDING DUMMY MEDIA DATA")

    # Initialize media model
    media_model = MediaModel(DB_PATH)

    # Check if media table exists
    print_info("Checking if media table exists...")
    cursor = media_model.execute_query(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='media'"
    )
    if not cursor or not cursor.fetchone():
        print_info("Media table doesn't exist. Creating it...")
        if not media_model.create_media_table():
            print_error("Failed to create media table. Exiting...")
            return False

    # Check if media already exists
    print_info("Checking existing media count...")
    cursor = media_model.execute_query("SELECT COUNT(*) as count FROM media")
    if cursor:
        count = cursor.fetchone()["count"]
        print_info(f"Found {count} existing media entries")

        if count >= 50:
            print_info("Database already has 50+ media entries. Skipping...")
            return True

    # Combine all media data
    all_media = MOVIES + TV_SHOWS + DOCUMENTARIES

    # Shuffle to randomize the order
    random.shuffle(all_media)

    # Limit to 50 entries
    media_to_add = all_media[:50]

    # Add media entries
    print_info(f"Adding {len(media_to_add)} media entries...")

    success_count = 0
    for media in media_to_add:
        success, message, media_id = media_model.create_media(
            media["name"], media["type"], media["year"]
        )

        if success:
            success_count += 1
            print_success(f"Added: {media['name']} ({media['year']}) - {media['type']}")
        else:
            print_error(f"Failed to add {media['name']}: {message}")

    print_info(
        f"Successfully added {success_count} out of {len(media_to_add)} media entries"
    )

    # Verify the total count
    cursor = media_model.execute_query("SELECT COUNT(*) as count FROM media")
    if cursor:
        total_count = cursor.fetchone()["count"]
        print_success(f"Total media entries in database: {total_count}")

    return True


def main():
    """Main
    entry point for the program"""
    print(f"Welcome to {APP_NAME} v{APP_VERSION} - Dummy Media Generator")
    print("-" * 70)
    print(f"Database path: {DB_PATH}")

    # Ensure data directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    # Add dummy media data
    add_dummy_media()

    print_header("PROCESS COMPLETED")


if __name__ == "__main__":
    main()
