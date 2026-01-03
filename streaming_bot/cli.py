#!/usr/bin/env python3
"""
Main CLI interface for the Streaming Expert Bot.

This provides an interactive command-line interface for asking questions
about broadcasting and streaming technologies.
"""

import sys
import time
import logging
from typing import Optional
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from streaming_bot.core.claude_client import ClaudeClient
from streaming_bot.utils.database import BotDatabase
from streaming_bot.utils.logger import setup_logging
from streaming_bot.config import config

logger = logging.getLogger(__name__)


class StreamingExpertCLI:
    """Interactive CLI for the Streaming Expert Bot."""

    def __init__(self):
        """Initialize the CLI interface."""
        self.client: Optional[ClaudeClient] = None
        self.db: Optional[BotDatabase] = None
        self.conversation_history = []

    def initialize(self):
        """Initialize bot components."""
        try:
            # Validate configuration
            config.validate()

            # Initialize Claude client
            self.client = ClaudeClient()

            # Initialize database
            self.db = BotDatabase()

            logger.info("Streaming Expert Bot initialized successfully")
            return True

        except ValueError as e:
            print(f"\n❌ Configuration Error: {e}")
            print("\nPlease ensure your .env file is set up correctly.")
            print("See .env.example for required variables.\n")
            return False
        except Exception as e:
            print(f"\n❌ Initialization Error: {e}\n")
            logger.error(f"Failed to initialize: {e}", exc_info=True)
            return False

    def print_welcome(self):
        """Print welcome message."""
        print("\n" + "=" * 70)
        print("🎥  STREAMING EXPERT BOT  🎥".center(70))
        print("=" * 70)
        print("\nYour AI assistant for broadcasting and streaming questions!")
        print("\nTopics: OBS, RTMP, encoding, streaming platforms, troubleshooting, etc.")
        print("\nCommands:")
        print("  - Type your question and press Enter")
        print("  - 'stats' - View bot statistics")
        print("  - 'history' - View recent questions")
        print("  - 'clear' - Clear conversation history")
        print("  - 'help' - Show this help message")
        print("  - 'quit' or 'exit' - Exit the bot")
        print("\n" + "=" * 70 + "\n")

    def print_stats(self):
        """Print bot usage statistics."""
        if not self.db:
            print("Database not initialized.")
            return

        stats = self.db.get_statistics()
        print("\n" + "=" * 50)
        print("📊 Bot Statistics".center(50))
        print("=" * 50)
        print(f"Total CLI interactions: {stats['total_cli_interactions']}")
        print(f"Total Twitter responses: {stats['total_twitter_responses']}")
        print(f"Twitter responses (24h): {stats['twitter_responses_24h']}")
        print(f"Errors (24h): {stats['errors_24h']}")
        print("=" * 50 + "\n")

    def print_history(self, limit: int = 5):
        """Print recent interaction history."""
        if not self.db:
            print("Database not initialized.")
            return

        interactions = self.db.get_recent_interactions(limit)

        if not interactions:
            print("\nNo interaction history yet.\n")
            return

        print("\n" + "=" * 50)
        print(f"📜 Recent Questions (last {limit})".center(50))
        print("=" * 50)

        for i, interaction in enumerate(interactions, 1):
            print(f"\n{i}. {interaction['question'][:80]}...")
            print(f"   Asked: {interaction['asked_at']}")
            if interaction['response_time_ms']:
                print(f"   Response time: {interaction['response_time_ms']}ms")

        print("=" * 50 + "\n")

    def ask_question(self, question: str, use_context: bool = True) -> Optional[str]:
        """
        Ask a question and get a response.

        Args:
            question: The user's question
            use_context: Whether to use conversation history

        Returns:
            The bot's response or None if error
        """
        if not self.client:
            print("Bot not initialized.")
            return None

        try:
            start_time = time.time()

            # Get response from Claude
            if use_context and self.conversation_history:
                response = self.client.ask_with_context(
                    question,
                    self.conversation_history
                )
            else:
                response = self.client.ask_question(question)

            end_time = time.time()
            response_time_ms = int((end_time - start_time) * 1000)

            # Update conversation history
            self.conversation_history.append({"role": "user", "content": question})
            self.conversation_history.append({"role": "assistant", "content": response})

            # Log to database
            if self.db:
                self.db.log_cli_interaction(question, response, response_time_ms)

            return response

        except Exception as e:
            print(f"\n❌ Error getting response: {e}\n")
            logger.error(f"Error in ask_question: {e}", exc_info=True)

            if self.db:
                self.db.log_error("ask_question", str(e), question)

            return None

    def clear_context(self):
        """Clear conversation history."""
        self.conversation_history = []
        print("\n✓ Conversation history cleared.\n")

    def run(self):
        """Run the interactive CLI loop."""
        # Setup logging
        setup_logging()

        # Initialize components
        if not self.initialize():
            return

        # Print welcome message
        self.print_welcome()

        # Main loop
        try:
            while True:
                # Get user input
                try:
                    user_input = input("You: ").strip()
                except EOFError:
                    print("\n")
                    break

                if not user_input:
                    continue

                # Handle commands
                command = user_input.lower()

                if command in ['quit', 'exit', 'q']:
                    print("\n👋 Thanks for using Streaming Expert Bot! Goodbye!\n")
                    break

                elif command == 'stats':
                    self.print_stats()
                    continue

                elif command == 'history':
                    self.print_history()
                    continue

                elif command == 'clear':
                    self.clear_context()
                    continue

                elif command == 'help':
                    self.print_welcome()
                    continue

                # Ask question
                print("\n🤖 Bot: ", end="", flush=True)
                response = self.ask_question(user_input)

                if response:
                    print(f"{response}\n")
                else:
                    print("Sorry, I couldn't generate a response. Please try again.\n")

        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Goodbye!\n")

        finally:
            # Cleanup
            if self.db:
                self.db.close()


def main():
    """Main entry point."""
    cli = StreamingExpertCLI()
    cli.run()


if __name__ == "__main__":
    main()
