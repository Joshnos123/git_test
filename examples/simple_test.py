#!/usr/bin/env python3
"""
Simple test script to verify the Streaming Expert Bot is working.

This script demonstrates basic usage of the bot's core functionality
without requiring user input.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from streaming_bot.core.claude_client import ClaudeClient
from streaming_bot.utils.database import BotDatabase
from streaming_bot.utils.logger import setup_logging
from streaming_bot.config import config

def test_basic_functionality():
    """Test basic bot functionality."""
    print("=" * 70)
    print("🎥 Streaming Expert Bot - Simple Test".center(70))
    print("=" * 70)
    print()

    # Setup logging
    logger = setup_logging()

    # Validate configuration
    try:
        config.validate()
        print("✓ Configuration validated")
    except ValueError as e:
        print(f"✗ Configuration error: {e}")
        print("\nPlease set ANTHROPIC_API_KEY in your .env file")
        return False

    # Initialize Claude client
    try:
        client = ClaudeClient()
        print("✓ Claude client initialized")
    except Exception as e:
        print(f"✗ Failed to initialize Claude client: {e}")
        return False

    # Initialize database
    try:
        db = BotDatabase()
        print("✓ Database initialized")
    except Exception as e:
        print(f"✗ Failed to initialize database: {e}")
        return False

    # Test questions
    test_questions = [
        "What is RTMP?",
        "What's a good bitrate for 1080p streaming?",
        "How do I reduce stream latency?"
    ]

    print("\n" + "=" * 70)
    print("Testing Bot Responses".center(70))
    print("=" * 70 + "\n")

    for i, question in enumerate(test_questions, 1):
        print(f"\n[Question {i}]")
        print(f"Q: {question}")
        print("-" * 70)

        try:
            response = client.ask_question(question)
            print(f"A: {response[:200]}...")
            print(f"\n✓ Response received ({len(response)} characters)")

            # Log to database
            db.log_cli_interaction(question, response)

        except Exception as e:
            print(f"✗ Error: {e}")
            continue

    # Show statistics
    print("\n" + "=" * 70)
    print("Bot Statistics".center(70))
    print("=" * 70)

    stats = db.get_statistics()
    print(f"\nTotal CLI interactions: {stats['total_cli_interactions']}")
    print(f"Total Twitter responses: {stats['total_twitter_responses']}")

    # Cleanup
    db.close()

    print("\n" + "=" * 70)
    print("✓ Test completed successfully!".center(70))
    print("=" * 70)
    print("\nYou can now run the interactive CLI with:")
    print("  python3 streaming_bot/cli.py")
    print()

    return True


if __name__ == "__main__":
    success = test_basic_functionality()
    sys.exit(0 if success else 1)
