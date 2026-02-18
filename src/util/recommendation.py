"""
Recommendation engine for media review system
"""

import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
from typing import Dict, List, Tuple

import pandas as pd

from src.models.base import BaseModel

try:
    from surprise import NMF, SVD, Dataset, KNNBasic, Reader, SlopeOne, accuracy
    from surprise.model_selection import cross_validate, train_test_split

    SURPRISE_AVAILABLE = True
except ImportError:
    SURPRISE_AVAILABLE = False


class RecommendationModel(BaseModel):
    """Complete recommendation model using Surprise library for collaborative filtering"""

    def __init__(self, db_path: str):
        super().__init__(db_path)
        self.model = None
        self.trainset = None
        self.dataset = None
        self.user_to_raw_id = {}
        self.raw_id_to_user = {}
        self.item_to_raw_id = {}
        self.raw_id_to_item = {}
        self.min_reviews_for_recommendation = 3

        if not SURPRISE_AVAILABLE:
            raise ImportError(
                "Surprise library not installed. Run: pip install scikit-surprise"
            )

    def load_data_from_db(self) -> bool:
        """Load review data from database and prepare Surprise dataset"""
        try:
            cursor = self.execute_query(
                "SELECT user_id, media_id, rating FROM reviews ORDER BY user_id, media_id"
            )

            if not cursor:
                return False

            data = []
            for row in cursor.fetchall():
                data.append([row["user_id"], row["media_id"], row["rating"]])

            if len(data) < 10:  # Need minimum data for meaningful recommendations
                return False

            # Create DataFrame
            df = pd.DataFrame(data, columns=["user_id", "media_id", "rating"])

            # Create Surprise dataset
            reader = Reader(rating_scale=(1, 5))
            self.dataset = Dataset.load_from_df(df, reader)

            # Build full trainset to get ID mappings
            self.trainset = self.dataset.build_full_trainset()

            # Store ID mappings for later use
            self.user_to_raw_id = self.trainset._raw2inner_id_users
            self.raw_id_to_user = {v: k for k, v in self.user_to_raw_id.items()}
            self.item_to_raw_id = self.trainset._raw2inner_id_items
            self.raw_id_to_item = {v: k for k, v in self.item_to_raw_id.items()}

            return True

        except Exception as e:
            print(f"Error loading data: {str(e)}")
            return False

    def train_model(
        self, algorithm: str = "SVD", verbose: bool = True
    ) -> Tuple[bool, str, float]:
        """
        Train the recommendation model

        Args:
            algorithm: 'SVD', 'KNN', 'NMF', or 'SlopeOne'
            verbose: Whether to print training information

        Returns:
            Tuple[bool, str, float]: (Success, Message, RMSE)
        """
        try:
            if not self.dataset:
                if not self.load_data_from_db():
                    return False, "Failed to load data from database", 0.0

            # Split data for evaluation
            trainset, testset = train_test_split(
                self.dataset, test_size=0.2, random_state=42
            )

            # Choose algorithm
            if algorithm.upper() == "SVD":
                self.model = SVD(
                    n_factors=50,
                    n_epochs=20,
                    lr_all=0.005,
                    reg_all=0.02,
                    random_state=42,
                )
            elif algorithm.upper() == "KNN":
                self.model = KNNBasic(
                    k=40, sim_options={"name": "cosine", "user_based": True}
                )
            elif algorithm.upper() == "NMF":
                self.model = NMF(n_factors=50, n_epochs=50, random_state=42)
            elif algorithm.upper() == "SLOPEONE":
                self.model = SlopeOne()
            else:
                return False, f"Unknown algorithm: {algorithm}", 0.0

            # Train the model
            self.model.fit(trainset)

            # Evaluate on test set
            predictions = self.model.test(testset)
            rmse = accuracy.rmse(predictions, verbose=verbose)

            # Store the full trainset for recommendations
            self.trainset = self.dataset.build_full_trainset()
            self.model.fit(self.trainset)

            return True, f"Model trained successfully with RMSE: {rmse:.3f}", rmse

        except Exception as e:
            return False, f"Error training model: {str(e)}", 0.0

    def get_user_recommendations(
        self, user_id: int, limit: int = 10, algorithm: str = "SVD"
    ) -> Tuple[bool, str, List[Dict]]:
        """
        Get recommendations for a user using Surprise algorithms

        Args:
            user_id: Target user ID
            limit: Number of recommendations to return
            algorithm: 'SVD', 'KNN', 'NMF', 'SlopeOne', or 'hybrid'
        """
        try:
            # Check if user has enough reviews
            user_reviews = self._get_user_review_count(user_id)
            if user_reviews < self.min_reviews_for_recommendation:
                return (
                    False,
                    f"User needs at least {self.min_reviews_for_recommendation} reviews for recommendations",
                    [],
                )

            if algorithm.lower() == "hybrid":
                return self._get_hybrid_recommendations(user_id, limit)
            else:
                return self._get_single_algorithm_recommendations(
                    user_id, limit, algorithm
                )

        except Exception as e:
            return False, f"Error generating recommendations: {str(e)}", []

    def _get_single_algorithm_recommendations(
        self, user_id: int, limit: int, algorithm: str
    ) -> Tuple[bool, str, List[Dict]]:
        """Get recommendations using a single algorithm"""
        try:
            # Train model if not already trained
            if not self.model or not self.trainset:
                success, message, rmse = self.train_model(algorithm)
                if not success:
                    return False, message, []

            # Check if user exists in training data
            if user_id not in self.user_to_raw_id:
                return self._get_popularity_based_recommendations(user_id, limit)

            # Get user's reviewed media
            user_reviewed = set(self._get_user_ratings(user_id).keys())

            # Get all available media
            cursor = self.execute_query(
                "SELECT media_id, media_name, media_type, average_rating, total_reviews FROM media"
            )

            if not cursor:
                return False, "No media found in database", []

            all_media = {row["media_id"]: dict(row) for row in cursor.fetchall()}

            # Generate predictions for unreviewed media
            predictions = []
            for media_id, media_info in all_media.items():
                if media_id not in user_reviewed:
                    # Predict rating
                    pred = self.model.predict(user_id, media_id)

                    media_info["recommendation_score"] = round(pred.est, 2)
                    media_info["confidence"] = round(
                        1.0 - abs(pred.est - 3.0) / 2.0, 2
                    )  # Confidence based on distance from neutral
                    media_info["recommendation_type"] = f"surprise_{algorithm.lower()}"
                    predictions.append(media_info)

            # Sort by predicted rating
            predictions.sort(key=lambda x: x["recommendation_score"], reverse=True)

            # Filter out low-confidence predictions if we have enough high-confidence ones
            high_confidence = [
                p for p in predictions if p["recommendation_score"] >= 4.0
            ]
            if len(high_confidence) >= limit:
                predictions = high_confidence

            return (
                True,
                f"Found {len(predictions[:limit])} recommendations using {algorithm}",
                predictions[:limit],
            )

        except Exception as e:
            return False, f"Error in single algorithm recommendations: {str(e)}", []

    def _get_hybrid_recommendations(
        self, user_id: int, limit: int
    ) -> Tuple[bool, str, List[Dict]]:
        """Get hybrid recommendations combining multiple algorithms"""
        try:
            algorithms = ["SVD", "KNN"]
            all_recommendations = {}

            for algo in algorithms:
                success, message, recs = self._get_single_algorithm_recommendations(
                    user_id, limit * 2, algo
                )
                if success:
                    for rec in recs:
                        media_id = rec["media_id"]
                        if media_id not in all_recommendations:
                            all_recommendations[media_id] = rec.copy()
                            all_recommendations[media_id]["algorithm_scores"] = {}
                            all_recommendations[media_id]["combined_score"] = 0.0

                        all_recommendations[media_id]["algorithm_scores"][algo] = rec[
                            "recommendation_score"
                        ]

            # Calculate combined scores
            for media_id, rec in all_recommendations.items():
                scores = rec["algorithm_scores"]

                # Weighted average (SVD gets higher weight)
                if "SVD" in scores and "KNN" in scores:
                    combined_score = (scores["SVD"] * 0.7) + (scores["KNN"] * 0.3)
                    rec["recommendation_type"] = "hybrid"
                elif "SVD" in scores:
                    combined_score = scores["SVD"]
                    rec["recommendation_type"] = "surprise_svd"
                elif "KNN" in scores:
                    combined_score = scores["KNN"]
                    rec["recommendation_type"] = "surprise_knn"
                else:
                    combined_score = 3.0  # Default neutral score
                    rec["recommendation_type"] = "fallback"

                rec["combined_score"] = round(combined_score, 2)
                rec["recommendation_score"] = rec["combined_score"]

                # Clean up temporary data
                del rec["algorithm_scores"]
                del rec["combined_score"]

            # Sort by combined score
            recommendations = list(all_recommendations.values())
            recommendations.sort(key=lambda x: x["recommendation_score"], reverse=True)

            return (
                True,
                f"Found {len(recommendations[:limit])} hybrid recommendations",
                recommendations[:limit],
            )

        except Exception as e:
            return False, f"Error in hybrid recommendations: {str(e)}", []

    def _get_popularity_based_recommendations(
        self, user_id: int, limit: int
    ) -> Tuple[bool, str, List[Dict]]:
        """Fallback to popularity-based recommendations for new users"""
        try:
            cursor = self.execute_query(
                """SELECT media_id, media_name, media_type, average_rating, total_reviews
                   FROM media
                   WHERE total_reviews >= 3 AND average_rating >= 4.0
                   ORDER BY average_rating DESC, total_reviews DESC
                   LIMIT ?""",
                (limit,),
            )

            if not cursor:
                return False, "No popular media found", []

            recommendations = []
            for row in cursor.fetchall():
                rec = dict(row)
                rec["recommendation_score"] = rec["average_rating"]
                rec["recommendation_type"] = "popularity_based"
                rec["confidence"] = round(min(rec["total_reviews"] / 10.0, 1.0), 2)
                recommendations.append(rec)

            return (
                True,
                f"Found {len(recommendations)} popularity-based recommendations (new user)",
                recommendations,
            )

        except Exception as e:
            return False, f"Error in popularity-based recommendations: {str(e)}", []

    def get_similar_users(
        self, user_id: int, n_users: int = 5
    ) -> Tuple[bool, str, List[Dict]]:
        """Find users similar to the given user"""
        try:
            if not self.model or not hasattr(self.model, "compute_similarities"):
                # Train KNN model for similarity computation
                success, message, rmse = self.train_model("KNN")
                if not success:
                    return False, message, []

            if user_id not in self.user_to_raw_id:
                return False, "User not found in training data", []

            inner_user_id = self.user_to_raw_id[user_id]

            # Get user similarities
            similarities = []
            for other_inner_id in range(self.trainset.n_users):
                if other_inner_id != inner_user_id:
                    sim = self.model.compute_similarities()[inner_user_id][
                        other_inner_id
                    ]
                    other_user_id = self.raw_id_to_user[other_inner_id]

                    # Get user info
                    cursor = self.execute_query(
                        """SELECT u.username, COUNT(r.review_id) as review_count, AVG(r.rating) as avg_rating
                           FROM users u
                           LEFT JOIN reviews r ON u.user_id = r.user_id
                           WHERE u.user_id = ?
                           GROUP BY u.user_id, u.username""",
                        (other_user_id,),
                    )

                    if cursor:
                        user_info = cursor.fetchone()
                        if user_info:
                            similarities.append(
                                {
                                    "user_id": other_user_id,
                                    "username": user_info["username"],
                                    "similarity_score": round(sim, 3),
                                    "review_count": user_info["review_count"],
                                    "avg_rating": round(user_info["avg_rating"], 2)
                                    if user_info["avg_rating"]
                                    else 0.0,
                                }
                            )

            # Sort by similarity and return top N
            similarities.sort(key=lambda x: x["similarity_score"], reverse=True)
            return (
                True,
                f"Found {len(similarities[:n_users])} similar users",
                similarities[:n_users],
            )

        except Exception as e:
            return False, f"Error finding similar users: {str(e)}", []

    def get_model_performance(self) -> Tuple[bool, str, Dict]:
        """Get model performance metrics using cross-validation"""
        try:
            if not self.dataset:
                if not self.load_data_from_db():
                    return False, "Failed to load data", {}

            # Perform cross-validation
            results = cross_validate(
                SVD(), self.dataset, measures=["RMSE", "MAE"], cv=3, verbose=False
            )

            performance = {
                "rmse_mean": round(results["test_rmse"].mean(), 3),
                "rmse_std": round(results["test_rmse"].std(), 3),
                "mae_mean": round(results["test_mae"].mean(), 3),
                "mae_std": round(results["test_mae"].std(), 3),
                "fit_time_mean": round(results["fit_time"].mean(), 3),
                "test_time_mean": round(results["test_time"].mean(), 3),
            }

            return True, "Performance metrics calculated successfully", performance

        except Exception as e:
            return False, f"Error calculating performance: {str(e)}", {}

    def get_trending_media(
        self, limit: int = 10, days: int = 30
    ) -> Tuple[bool, str, List[Dict]]:
        """Get trending media based on recent reviews and ratings"""
        try:
            cursor = self.execute_query(
                """SELECT m.media_id, m.media_name, m.media_type, m.average_rating, 
                          COUNT(r.review_id) as recent_reviews,
                          AVG(r.rating) as recent_avg_rating
                   FROM media m
                   JOIN reviews r ON m.media_id = r.media_id
                   WHERE r.created_at >= datetime('now', '-{} days')
                   GROUP BY m.media_id, m.media_name, m.media_type, m.average_rating
                   HAVING recent_reviews >= 2
                   ORDER BY recent_reviews DESC, recent_avg_rating DESC
                   LIMIT ?""".format(days),
                (limit,),
            )

            if not cursor:
                return False, "No trending media found", []

            trending = []
            for row in cursor.fetchall():
                media_info = dict(row)
                media_info["trending_score"] = round(
                    (media_info["recent_reviews"] * media_info["recent_avg_rating"])
                    / 5.0,
                    2,
                )
                trending.append(media_info)

            return True, f"Found {len(trending)} trending media", trending

        except Exception as e:
            return False, f"Error getting trending media: {str(e)}", []

    def get_recommendation_explanation(
        self, user_id: int, media_id: int
    ) -> Tuple[bool, str]:
        """Get explanation for why a media was recommended"""
        try:
            if not self.model:
                return False, "Model not trained"

            # Get prediction details
            pred = self.model.predict(user_id, media_id)

            explanation_parts = []

            # Add prediction confidence
            explanation_parts.append(f"Predicted rating: {pred.est:.1f}/5.0")

            # Get user's rating patterns
            user_ratings = self._get_user_ratings(user_id)
            if user_ratings:
                avg_user_rating = sum(user_ratings.values()) / len(user_ratings)
                explanation_parts.append(
                    f"Your average rating: {avg_user_rating:.1f}/5.0"
                )

            # Get media info
            cursor = self.execute_query(
                "SELECT media_type, average_rating FROM media WHERE media_id = ?",
                (media_id,),
            )

            if cursor:
                media_info = cursor.fetchone()
                if media_info:
                    explanation_parts.append(
                        f"This {media_info['media_type']} has an average rating of {media_info['average_rating']:.1f}/5.0"
                    )

            explanation = " | ".join(explanation_parts)
            return True, explanation

        except Exception as e:
            return False, f"Error generating explanation: {str(e)}"

    def get_user_stats(self, user_id: int) -> Tuple[bool, str, Dict]:
        """Get comprehensive user statistics"""
        try:
            cursor = self.execute_query(
                """SELECT 
                   COUNT(*) as total_reviews,
                   AVG(rating) as avg_rating,
                   MIN(rating) as min_rating,
                   MAX(rating) as max_rating,
                   COUNT(DISTINCT media_id) as unique_media
                   FROM reviews WHERE user_id = ?""",
                (user_id,),
            )

            if not cursor:
                return False, "User not found", {}

            stats = dict(cursor.fetchone())

            # Get media type preferences
            cursor = self.execute_query(
                """SELECT m.media_type, COUNT(*) as count, AVG(r.rating) as avg_rating
                   FROM reviews r
                   JOIN media m ON r.media_id = m.media_id
                   WHERE r.user_id = ?
                   GROUP BY m.media_type
                   ORDER BY count DESC""",
                (user_id,),
            )

            if cursor:
                preferences = []

                for row in cursor.fetchall():
                    preferences.append(
                        {
                            "media_type": row["media_type"],
                            "count": row["count"],
                            "avg_rating": round(row["avg_rating"], 2),
                        }
                    )
                stats["preferences"] = preferences

            return True, "User statistics retrieved successfully", stats

        except Exception as e:
            return False, f"Error getting user stats: {str(e)}", {}

    def get_media_recommendations_for_user(
        self, user_id: int, media_type: str = None, limit: int = 10
    ) -> Tuple[bool, str, List[Dict]]:
        """Get recommendations filtered by media type"""
        try:
            success, message, recommendations = self.get_user_recommendations(
                user_id, limit * 2
            )

            if not success:
                return success, message, recommendations

            if media_type:
                filtered_recs = [
                    rec
                    for rec in recommendations
                    if rec["media_type"].lower() == media_type.lower()
                ]
                return (
                    True,
                    f"Found {len(filtered_recs[:limit])} {media_type} recommendations",
                    filtered_recs[:limit],
                )

            return success, message, recommendations[:limit]

        except Exception as e:
            return False, f"Error getting filtered recommendations: {str(e)}", []

    def retrain_model(self, algorithm: str = "SVD") -> Tuple[bool, str]:
        """Retrain the model with fresh data"""
        try:
            # Clear existing model and data
            self.model = None
            self.trainset = None
            self.dataset = None

            # Reload and retrain
            if self.load_data_from_db():
                success, message, rmse = self.train_model(algorithm)
                return success, message
            else:
                return False, "Failed to load data for retraining"

        except Exception as e:
            return False, f"Error retraining model: {str(e)}"

    def _get_user_ratings(self, user_id: int) -> Dict[int, float]:
        """Get all ratings by a user"""
        try:
            cursor = self.execute_query(
                "SELECT media_id, rating FROM reviews WHERE user_id = ?", (user_id,)
            )

            if cursor:
                return {
                    row["media_id"]: float(row["rating"]) for row in cursor.fetchall()
                }
            return {}
        except Exception:
            return {}

    def _get_user_review_count(self, user_id: int) -> int:
        """Get the number of reviews by a user"""
        try:
            cursor = self.execute_query(
                "SELECT COUNT(*) as count FROM reviews WHERE user_id = ?", (user_id,)
            )

            if cursor:
                result = cursor.fetchone()
                return result["count"] if result else 0
            return 0
        except Exception:
            return 0
