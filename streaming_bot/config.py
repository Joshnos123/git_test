"""
Configuration settings for the Streaming Expert Bot.
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Main configuration class for the bot."""

    # API Keys
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    TWITTER_API_KEY: Optional[str] = os.getenv("TWITTER_API_KEY")
    TWITTER_API_SECRET: Optional[str] = os.getenv("TWITTER_API_SECRET")
    TWITTER_ACCESS_TOKEN: Optional[str] = os.getenv("TWITTER_ACCESS_TOKEN")
    TWITTER_ACCESS_SECRET: Optional[str] = os.getenv("TWITTER_ACCESS_SECRET")
    TWITTER_BEARER_TOKEN: Optional[str] = os.getenv("TWITTER_BEARER_TOKEN")

    # Claude API Settings
    CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5-20250929")
    CLAUDE_MAX_TOKENS: int = int(os.getenv("CLAUDE_MAX_TOKENS", "2000"))
    CLAUDE_TEMPERATURE: float = float(os.getenv("CLAUDE_TEMPERATURE", "0.7"))

    # Bot Behavior Settings
    MAX_RESPONSES_PER_HOUR: int = int(os.getenv("MAX_RESPONSES_PER_HOUR", "10"))
    MIN_CONFIDENCE_SCORE: float = float(os.getenv("MIN_CONFIDENCE_SCORE", "0.7"))
    RESPONSE_CHARACTER_LIMIT: int = int(os.getenv("RESPONSE_CHARACTER_LIMIT", "280"))

    # Twitter Monitoring Settings
    TWITTER_SEARCH_INTERVAL_MINUTES: int = int(os.getenv("TWITTER_SEARCH_INTERVAL_MINUTES", "15"))
    MAX_TWEET_AGE_HOURS: int = int(os.getenv("MAX_TWEET_AGE_HOURS", "2"))

    # Database Settings
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "data/bot_database.db")

    # Logging Settings
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "logs/streaming_bot.log")

    # Bot Identity
    BOT_SIGNATURE: str = os.getenv("BOT_SIGNATURE", "🤖 Broadcast Bot")
    BOT_NAME: str = os.getenv("BOT_NAME", "Streaming Expert Bot")

    @classmethod
    def validate(cls) -> bool:
        """Validate that required configuration is present."""
        if not cls.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY is required. Please set it in your .env file.")
        return True


# Create a singleton instance
config = Config()
