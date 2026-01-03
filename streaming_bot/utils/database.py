"""
Database utilities for tracking bot interactions and preventing duplicates.
"""

import sqlite3
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

from ..config import config

logger = logging.getLogger(__name__)


class BotDatabase:
    """SQLite database for tracking bot interactions."""

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path or config.DATABASE_PATH

        # Create data directory if needed
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row  # Access columns by name
        self._create_tables()

        logger.info(f"Database initialized at {self.db_path}")

    def _create_tables(self):
        """Create necessary database tables."""
        cursor = self.conn.cursor()

        # Table for tracking Twitter responses
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS twitter_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tweet_id TEXT UNIQUE NOT NULL,
                tweet_text TEXT NOT NULL,
                tweet_author TEXT,
                our_response TEXT NOT NULL,
                confidence_score REAL,
                responded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                success BOOLEAN DEFAULT 1
            )
        """)

        # Table for tracking questions asked via CLI/API
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cli_interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                response TEXT NOT NULL,
                asked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                response_time_ms INTEGER
            )
        """)

        # Table for tracking errors
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS error_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                error_type TEXT NOT NULL,
                error_message TEXT NOT NULL,
                context TEXT,
                occurred_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_tweet_id ON twitter_responses(tweet_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_responded_at ON twitter_responses(responded_at)
        """)

        self.conn.commit()
        logger.debug("Database tables created/verified")

    def has_responded_to_tweet(self, tweet_id: str) -> bool:
        """
        Check if we've already responded to a tweet.

        Args:
            tweet_id: Twitter tweet ID

        Returns:
            True if we've already responded
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) as count FROM twitter_responses WHERE tweet_id = ?",
            (tweet_id,)
        )
        result = cursor.fetchone()
        return result["count"] > 0

    def log_twitter_response(
        self,
        tweet_id: str,
        tweet_text: str,
        tweet_author: str,
        response: str,
        confidence_score: float,
        success: bool = True
    ) -> int:
        """
        Log a Twitter response to the database.

        Args:
            tweet_id: Twitter tweet ID
            tweet_text: Original tweet text
            tweet_author: Tweet author username
            response: Our bot response
            confidence_score: Confidence score for the response
            success: Whether the response was posted successfully

        Returns:
            Row ID of inserted record
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO twitter_responses
            (tweet_id, tweet_text, tweet_author, our_response, confidence_score, success)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (tweet_id, tweet_text, tweet_author, response, confidence_score, success))

        self.conn.commit()
        row_id = cursor.lastrowid

        logger.info(f"Logged Twitter response to tweet {tweet_id}")
        return row_id

    def log_cli_interaction(
        self,
        question: str,
        response: str,
        response_time_ms: Optional[int] = None
    ) -> int:
        """
        Log a CLI/API interaction.

        Args:
            question: User's question
            response: Bot's response
            response_time_ms: Response time in milliseconds

        Returns:
            Row ID of inserted record
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO cli_interactions (question, response, response_time_ms)
            VALUES (?, ?, ?)
        """, (question, response, response_time_ms))

        self.conn.commit()
        row_id = cursor.lastrowid

        logger.debug(f"Logged CLI interaction (ID: {row_id})")
        return row_id

    def log_error(
        self,
        error_type: str,
        error_message: str,
        context: Optional[str] = None
    ) -> int:
        """
        Log an error to the database.

        Args:
            error_type: Type of error
            error_message: Error message
            context: Additional context about the error

        Returns:
            Row ID of inserted record
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO error_log (error_type, error_message, context)
            VALUES (?, ?, ?)
        """, (error_type, error_message, context))

        self.conn.commit()
        row_id = cursor.lastrowid

        logger.error(f"Logged error: {error_type} - {error_message}")
        return row_id

    def get_response_count_last_hour(self) -> int:
        """
        Get number of Twitter responses in the last hour.

        Returns:
            Count of responses
        """
        cursor = self.conn.cursor()
        one_hour_ago = datetime.now() - timedelta(hours=1)

        cursor.execute("""
            SELECT COUNT(*) as count FROM twitter_responses
            WHERE responded_at > ?
        """, (one_hour_ago,))

        result = cursor.fetchone()
        return result["count"]

    def get_recent_interactions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent CLI interactions.

        Args:
            limit: Maximum number of interactions to return

        Returns:
            List of interaction dictionaries
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM cli_interactions
            ORDER BY asked_at DESC
            LIMIT ?
        """, (limit,))

        return [dict(row) for row in cursor.fetchall()]

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get bot usage statistics.

        Returns:
            Dictionary of statistics
        """
        cursor = self.conn.cursor()

        # Total responses
        cursor.execute("SELECT COUNT(*) as count FROM twitter_responses")
        total_twitter = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) as count FROM cli_interactions")
        total_cli = cursor.fetchone()["count"]

        # Responses in last 24 hours
        yesterday = datetime.now() - timedelta(days=1)
        cursor.execute("""
            SELECT COUNT(*) as count FROM twitter_responses
            WHERE responded_at > ?
        """, (yesterday,))
        twitter_24h = cursor.fetchone()["count"]

        # Errors in last 24 hours
        cursor.execute("""
            SELECT COUNT(*) as count FROM error_log
            WHERE occurred_at > ?
        """, (yesterday,))
        errors_24h = cursor.fetchone()["count"]

        return {
            "total_twitter_responses": total_twitter,
            "total_cli_interactions": total_cli,
            "twitter_responses_24h": twitter_24h,
            "errors_24h": errors_24h,
        }

    def close(self):
        """Close database connection."""
        self.conn.close()
        logger.info("Database connection closed")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
