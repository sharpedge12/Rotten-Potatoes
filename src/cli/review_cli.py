"""
CLI Review management interface
"""

import csv
from typing import Dict, List, Optional

from src.models import Notify

from ..models.media import MediaModel
from ..models.review import ReviewModel


class ReviewCLI:
    """CLI Review management handler"""

    def __init__(self, db_path: str = "data/my_app.db"):
        self.review_model = ReviewModel(db_path)
        self.media_model = MediaModel(db_path)
        self.notify_model = Notify(db_path)

    def show_reviews(self, user_id: int):
        """Show user's reviews"""
        print("\n" + "=" * 60)
        print("YOUR REVIEWS")
        print("=" * 60)

        reviews = self.review_model.get_reviews_by_user(user_id)

        if not reviews:
            print("You haven't written any reviews yet.")
            return

        print(f"\nFound {len(reviews)} review(s):\n")

        for i, review in enumerate(reviews, 1):
            stars = "⭐" * review["rating"]
            print(f"{i}. {review['media_name']} ({review['media_type']})")
            print(f"   Rating: {stars} ({review['rating']}/5)")
            print(
                f"   Review: {review['review_text'][:100]}{'...' if len(review['review_text']) > 100 else ''}"
            )
            print(f"   Created: {review['created_at']}")
            if review["updated_at"] != review["created_at"]:
                print(f"   Updated: {review['updated_at']}")
            print(f"   Review ID: {review['review_id']}")
            print()

    def add_review(self, user_id: int):
        """Add a new review"""
        print("\n" + "=" * 50)
        print("ADD NEW REVIEW")
        print("=" * 50)

        # First, let user select media
        media_id = self._select_media()
        if not media_id:
            return

        # Check if user already reviewed this media
        existing_reviews = self.review_model.get_reviews_by_user(user_id)
        if any(r["media_id"] == media_id for r in existing_reviews):
            print(
                "❌ You have already reviewed this media. Use 'Update Review' instead."
            )
            return

        # Get rating
        while True:
            try:
                rating = int(input("Rating (1-5 stars): ").strip())
                if 1 <= rating <= 5:
                    break
                else:
                    print("Rating must be between 1 and 5.")
            except ValueError:
                print("Please enter a valid number.")

        # Get review text
        print("\nEnter your review (press Enter twice to finish):")
        review_lines = []
        empty_lines = 0

        while empty_lines < 2:
            line = input()
            if line.strip() == "":
                empty_lines += 1
            else:
                empty_lines = 0
            review_lines.append(line)

        # Remove trailing empty lines
        while review_lines and review_lines[-1].strip() == "":
            review_lines.pop()

        review_text = "\n".join(review_lines).strip()

        if not review_text:
            print("❌ Review text cannot be empty.")
            return

        # Create review
        success, message, review_id = self.review_model.create_review(
            user_id, media_id, rating, review_text
        )

        if success:
            print(f"✅ {message}")
            print(f"Review ID: {review_id}")
            # self.notify_model.create_review_notification(media_id, review_id, user_id)
        else:
            print(f"❌ {message}")

    def update_review(self, user_id: int):
        """Update an existing review"""
        print("\n" + "=" * 50)
        print("UPDATE REVIEW")
        print("=" * 50)

        # Show user's reviews
        reviews = self.review_model.get_reviews_by_user(user_id)

        if not reviews:
            print("You haven't written any reviews yet.")
            return

        print("Your reviews:")
        for i, review in enumerate(reviews, 1):
            stars = "⭐" * review["rating"]
            print(f"{i}. {review['media_name']} - {stars} ({review['rating']}/5)")
            print(f"   Review ID: {review['review_id']}")

        # Select review to update
        while True:
            try:
                choice = input(
                    f"\nSelect review to update (1-{len(reviews)}) or 'cancel': "
                ).strip()
                if choice.lower() == "cancel":
                    return

                review_num = int(choice)
                if 1 <= review_num <= len(reviews):
                    selected_review = reviews[review_num - 1]
                    break
                else:
                    print(f"Please enter a number between 1 and {len(reviews)}.")
            except ValueError:
                print("Please enter a valid number or 'cancel'.")

        # Show current review
        print(f"\nCurrent review for '{selected_review['media_name']}':")
        print(
            f"Rating: {'⭐' * selected_review['rating']} ({selected_review['rating']}/5)"
        )
        print(f"Text: {selected_review['review_text']}")

        # Ask what to update
        print("\nWhat would you like to update?")
        print("1. Rating only")
        print("2. Review text only")
        print("3. Both rating and text")
        print("4. Cancel")

        update_choice = input("Choose option (1-4): ").strip()

        new_rating = None
        new_text = None

        if update_choice in ["1", "3"]:
            # Update rating
            while True:
                try:
                    new_rating = int(
                        input(
                            f"New rating (1-5, current: {selected_review['rating']}): "
                        ).strip()
                    )
                    if 1 <= new_rating <= 5:
                        break
                    else:
                        print("Rating must be between 1 and 5.")
                except ValueError:
                    print("Please enter a valid number.")

        if update_choice in ["2", "3"]:
            # Update text
            print(f"\nCurrent text: {selected_review['review_text']}")
            print("\nEnter new review text (press Enter twice to finish):")
            review_lines = []
            empty_lines = 0

            while empty_lines < 2:
                line = input()
                if line.strip() == "":
                    empty_lines += 1
                else:
                    empty_lines = 0
                review_lines.append(line)

            # Remove trailing empty lines
            while review_lines and review_lines[-1].strip() == "":
                review_lines.pop()

            new_text = "\n".join(review_lines).strip()

            if not new_text:
                print("❌ Review text cannot be empty.")
                return

        if update_choice == "4":
            print("Update cancelled.")
            return

        if update_choice not in ["1", "2", "3"]:
            print("❌ Invalid choice.")
            return

        # Update review
        success, message = self.review_model.update_review(
            selected_review["review_id"], user_id, new_rating, new_text
        )

        if success:
            print(f"✅ {message}")
        else:
            print(f"❌ {message}")

    def delete_review(self, user_id: int):
        """Delete a review"""
        print("\n" + "=" * 50)
        print("DELETE REVIEW")
        print("=" * 50)

        # Show user's reviews
        reviews = self.review_model.get_reviews_by_user(user_id)

        if not reviews:
            print("You haven't written any reviews yet.")
            return

        print("Your reviews:")
        for i, review in enumerate(reviews, 1):
            stars = "⭐" * review["rating"]
            print(f"{i}. {review['media_name']} - {stars} ({review['rating']}/5)")
            print(f"   Review ID: {review['review_id']}")

        # Select review to delete
        while True:
            try:
                choice = input(
                    f"\nSelect review to delete (1-{len(reviews)}) or 'cancel': "
                ).strip()
                if choice.lower() == "cancel":
                    return

                review_num = int(choice)
                if 1 <= review_num <= len(reviews):
                    selected_review = reviews[review_num - 1]
                    break
                else:
                    print(f"Please enter a number between 1 and {len(reviews)}.")
            except ValueError:
                print("Please enter a valid number or 'cancel'.")

        # Show review to be deleted
        print("\nReview to delete:")
        print(f"Media: {selected_review['media_name']}")
        print(
            f"Rating: {'⭐' * selected_review['rating']} ({selected_review['rating']}/5)"
        )
        print(
            f"Text: {selected_review['review_text'][:100]}{'...' if len(selected_review['review_text']) > 100 else ''}"
        )

        # Confirm deletion
        confirm = (
            input("\n⚠️  Are you sure you want to delete this review? (y/N): ")
            .strip()
            .lower()
        )
        if confirm != "y":
            print("Deletion cancelled.")
            return

        # Delete review
        success, message = self.review_model.delete_review(
            selected_review["review_id"], user_id
        )

        if success:
            print(f"✅ {message}")
        else:
            print(f"❌ {message}")

    def add_bulk_reviews(self, user_id: int):
        """Add multiple reviews from file or manual input"""
        print("\n" + "=" * 50)
        print("BULK ADD REVIEWS")
        print("=" * 50)

        print("Choose input method:")
        print("1. Manual input (enter multiple reviews)")
        print("2. Import from JSON file")
        print("3. Cancel")

        choice = input("Choose option (1-4): ").strip()

        if choice == "1":
            self._bulk_manual_input(user_id)
        elif choice == "2":
            self._bulk_from_csv(user_id)
        elif choice == "3":
            print("Cancelled.")
        else:
            print("❌ Invalid choice.")

    def _bulk_manual_input(self, user_id: int):
        """Manual bulk review input"""
        print("\nManual bulk review entry:")
        print("Enter reviews one by one. Type 'done' when finished.\n")

        reviews_data = []

        while True:
            print(f"\n--- Review #{len(reviews_data) + 1} ---")

            # Check if user wants to finish
            if len(reviews_data) > 0:
                continue_input = input("Add another review? (y/N): ").strip().lower()
                if continue_input != "y":
                    break

            # Select media
            media_id = self._select_media()
            if not media_id:
                continue

            # Check for duplicate
            if any(r["media_id"] == media_id for r in reviews_data):
                print("❌ You've already added a review for this media in this batch.")
                continue

            # Get rating
            while True:
                try:
                    rating = int(input("Rating (1-5): ").strip())
                    if 1 <= rating <= 5:
                        break
                    else:
                        print("Rating must be between 1 and 5.")
                except ValueError:
                    print("Please enter a valid number.")

            # Get review text
            review_text = input("Review text: ").strip()
            if not review_text:
                print("❌ Review text cannot be empty.")
                continue

            reviews_data.append(
                {
                    "user_id": user_id,
                    "media_id": media_id,
                    "rating": rating,
                    "review_text": review_text,
                }
            )

            print(f"✅ Review #{len(reviews_data)} added to batch.")

        if not reviews_data:
            print("No reviews to create.")
            return

        # Create bulk reviews
        self._process_bulk_reviews(reviews_data)

    def _bulk_from_csv(self, user_id: int):
        """Import reviews from CSV file with update handling"""
        filename = input("Enter CSV filename: ").strip()

        try:
            reviews_data = []

            with open(filename, "r", newline="") as f:
                reader = csv.DictReader(f)

                for row in reader:
                    if all(key in row for key in ["media_id", "rating", "review_text"]):
                        try:
                            reviews_data.append(
                                {
                                    "user_id": user_id,
                                    "media_id": int(row["media_id"]),
                                    "rating": int(row["rating"]),
                                    "review_text": row["review_text"],
                                }
                            )
                        except ValueError:
                            print(f"⚠️  Skipping invalid row: {row}")
                    else:
                        print(f"⚠️  Skipping row with missing fields: {row}")

            if reviews_data:
                # Ask user what to do with duplicates
                print(f"\nFound {len(reviews_data)} reviews to import.")
                print("How should duplicate reviews (same media) be handled?")
                print("1. Skip duplicates (keep existing reviews)")
                print("2. Update existing reviews with new data")
                print("3. Cancel import")

                while True:
                    choice = input("Choose option (1-3): ").strip()
                    if choice in ["1", "2", "3"]:
                        break
                    print("Invalid choice. Please enter 1, 2, or 3.")

                if choice == "3":
                    print("Import cancelled.")
                    return
                elif choice == "1":
                    self._process_bulk_reviews_skip_duplicates(reviews_data)
                elif choice == "2":
                    self._process_bulk_reviews_with_updates(reviews_data)
            else:
                print("❌ No valid reviews found in file.")

        except FileNotFoundError:
            print(f"❌ File '{filename}' not found.")
        except Exception as e:
            print(f"❌ Error reading file: {e}")

    def _process_bulk_reviews_skip_duplicates(self, reviews_data: List[Dict]):
        """Process bulk review creation, skipping duplicates"""
        print(f"\nProcessing {len(reviews_data)} reviews (skipping duplicates)...")

        created_ids = []
        skipped_reviews = []
        failed_reviews = []

        for i, review_data in enumerate(reviews_data):
            try:
                # Check if review already exists
                cursor = self.review_model.execute_query(
                    "SELECT review_id FROM reviews WHERE user_id = ? AND media_id = ?",
                    (review_data["user_id"], review_data["media_id"]),
                )

                if cursor and cursor.fetchone():
                    skipped_reviews.append(
                        f"Review {i + 1}: Already reviewed this media"
                    )
                    continue

                # Create new review
                success, message, review_id = self.review_model.create_review(
                    review_data["user_id"],
                    review_data["media_id"],
                    review_data["rating"],
                    review_data["review_text"],
                )

                if success:
                    created_ids.append(review_id)
                    print(
                        f"✅ Created review {i + 1}: Rating {review_data['rating']}/5"
                    )
                else:
                    failed_reviews.append(f"Review {i + 1}: {message}")
                    print(f"❌ Failed review {i + 1}: {message}")

            except Exception as e:
                failed_reviews.append(f"Review {i + 1}: {str(e)}")
                print(f"❌ Error with review {i + 1}: {str(e)}")

        # Print summary
        print("\n📊 Import Summary:")
        print(f"✅ Created: {len(created_ids)} reviews")
        print(f"⏭️  Skipped: {len(skipped_reviews)} reviews (duplicates)")
        print(f"❌ Failed: {len(failed_reviews)} reviews")

        if created_ids:
            print(f"Created review     IDs: {created_ids}")

    def _process_bulk_reviews_with_updates(self, reviews_data: List[Dict]):
        """Process bulk review creation/updates"""
        print(f"\nProcessing {len(reviews_data)} reviews (updating existing)...")

        created_ids = []
        updated_ids = []
        failed_reviews = []

        for i, review_data in enumerate(reviews_data):
            try:
                # Check if review already exists
                cursor = self.review_model.execute_query(
                    "SELECT review_id FROM reviews WHERE user_id = ? AND media_id = ?",
                    (review_data["user_id"], review_data["media_id"]),
                )

                existing_review = cursor.fetchone() if cursor else None

                if existing_review:
                    # Update existing review
                    success, message = self.review_model.update_review(
                        existing_review["review_id"],
                        review_data["user_id"],
                        review_data["rating"],
                        review_data["review_text"],
                    )

                    if success:
                        updated_ids.append(existing_review["review_id"])
                        print(
                            f"🔄 Updated review {i + 1}: Rating {review_data['rating']}/5"
                        )
                    else:
                        failed_reviews.append(f"Review {i + 1}: {message}")
                        print(f"❌ Failed to update review {i + 1}: {message}")
                else:
                    # Create new review
                    success, message, review_id = self.review_model.create_review(
                        review_data["user_id"],
                        review_data["media_id"],
                        review_data["rating"],
                        review_data["review_text"],
                    )

                    if success:
                        created_ids.append(review_id)
                        print(
                            f"✅ Created review {i + 1}: Rating {review_data['rating']}/5"
                        )
                    else:
                        failed_reviews.append(f"Review {i + 1}: {message}")
                        print(f"❌ Failed to create review {i + 1}: {message}")

            except Exception as e:
                failed_reviews.append(f"Review {i + 1}: {str(e)}")
                print(f"❌ Error with review {i + 1}: {str(e)}")

        # Print summary
        print("\n📊 Import Summary:")
        print(f"✅ Created: {len(created_ids)} reviews")
        print(f"🔄 Updated: {len(updated_ids)} reviews")
        print(f"❌ Failed: {len(failed_reviews)} reviews")

        if created_ids:
            print(f"Created review IDs: {created_ids}")
        if updated_ids:
            print(f"Updated review IDs: {updated_ids}")

    def _process_bulk_reviews(self, reviews_data: List[Dict]):
        """Process bulk review creation"""
        print(f"\nProcessing {len(reviews_data)} reviews...")

        success, message, created_ids = self.review_model.bulk_create_reviews(
            reviews_data
        )

        print(f"\n{message}")

        if created_ids:
            print(f"Created review IDs: {created_ids}")

    def _select_media(self) -> Optional[int]:
        """Helper method to select media"""
        print("\nSelect media:")
        print("1. Search by name")
        print("2. Browse all media")
        print("3. Enter media ID directly")
        print("4. Cancel")

        choice = input("Choose option (1-4): ").strip()

        if choice == "1":
            return self._search_and_select_media()
        elif choice == "2":
            return self._browse_and_select_media()
        elif choice == "3":
            return self._enter_media_id()
        elif choice == "4":
            return None
        else:
            print("❌ Invalid choice.")
            return None

    def _search_and_select_media(self) -> Optional[int]:
        """Search and select media"""
        query = input("Enter search term: ").strip()
        if not query:
            return None

        media_list = self.media_model.search_media(query)

        if not media_list:
            print("No media found.")
            return None

        print(f"\nFound {len(media_list)} media:")
        for i, media in enumerate(media_list[:10], 1):  # Show max 10 results
            print(
                f"{i}. {media['media_name']} ({media['media_type']}) - {media.get('release_year', 'N/A')}"
            )

        if len(media_list) > 10:
            print(f"... and {len(media_list) - 10} more")

        while True:
            try:
                choice = input(
                    f"Select media (1-{min(10, len(media_list))}) or 'cancel': "
                ).strip()
                if choice.lower() == "cancel":
                    return None

                media_num = int(choice)
                if 1 <= media_num <= min(10, len(media_list)):
                    return media_list[media_num - 1]["media_id"]
                else:
                    print(
                        f"Please enter a number between 1 and {min(10, len(media_list))}."
                    )
            except ValueError:
                print("Please enter a valid number or 'cancel'.")

    def _browse_and_select_media(self) -> Optional[int]:
        """Browse and select media"""
        media_list = self.media_model.get_all_media(20)  # Get first 20

        if not media_list:
            print("No media found.")
            return None

        print("\nAvailable media (showing first 20):")
        for i, media in enumerate(media_list, 1):
            print(
                f"{i}. {media['media_name']} ({media['media_type']}) - {media.get('release_year', 'N/A')}"
            )

        while True:
            try:
                choice = input(
                    f"Select media (1-{len(media_list)}) or 'cancel': "
                ).strip()
                if choice.lower() == "cancel":
                    return None

                media_num = int(choice)
                if 1 <= media_num <= len(media_list):
                    return media_list[media_num - 1]["media_id"]
                else:
                    print(f"Please enter a number between 1 and {len(media_list)}.")
            except ValueError:
                print("Please enter a valid number or 'cancel'.")

    def _enter_media_id(self) -> Optional[int]:
        """Enter media ID directly"""
        while True:
            try:
                media_id = int(input("Enter media ID: ").strip())

                # Verify media exists
                media = self.media_model.get_media_by_id(media_id)
                if media:
                    print(f"Selected: {media['media_name']} ({media['media_type']})")
                    return media_id
                else:
                    print("❌ Media not found.")
                    return None
            except ValueError:
                print("Please enter a valid number.")

    def show_review_stats(self, user_id: int):
        """Show review statistics"""
        print("\n" + "=" * 50)
        print("REVIEW STATISTICS")
        print("=" * 50)

        stats = self.review_model.get_review_stats(user_id)

        if not stats or stats.get("total_reviews", 0) == 0:
            print("No reviews found.")
            return

        print(f"Total Reviews: {stats['total_reviews']}")
        print(f"Average Rating: {stats['avg_rating']:.2f}/5.0")
        print(f"Highest Rating: {stats['max_rating']}/5")
        print(f"Lowest Rating: {stats['min_rating']}/5")
        print(f"Unique Media Reviewed: {stats['unique_media']}")

        # Rating distribution
        print("\nRating Distribution:")
        for rating in range(1, 6):
            cursor = self.review_model.execute_query(
                "SELECT COUNT(*) as count FROM reviews WHERE user_id = ? AND rating = ?",
                (user_id, rating),
            )
            if cursor:
                count = cursor.fetchone()["count"]
                stars = "⭐" * rating
                bar = (
                    "█" * (count * 20 // stats["total_reviews"])
                    if stats["total_reviews"] > 0
                    else ""
                )
                print(f"{stars} ({rating}): {count:3d} {bar}")
