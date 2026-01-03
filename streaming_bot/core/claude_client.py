"""
Claude API client for generating expert responses.
"""

import logging
from typing import Optional, Dict, Any
from anthropic import Anthropic, APIError, APIConnectionError, RateLimitError

from ..config import config
from .prompts import BROADCASTING_EXPERT_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class ClaudeClient:
    """Client for interacting with Claude API."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Claude client.

        Args:
            api_key: Anthropic API key. If not provided, uses config.
        """
        self.api_key = api_key or config.ANTHROPIC_API_KEY
        if not self.api_key:
            raise ValueError("Anthropic API key is required")

        self.client = Anthropic(api_key=self.api_key)
        self.model = config.CLAUDE_MODEL
        self.max_tokens = config.CLAUDE_MAX_TOKENS
        self.temperature = config.CLAUDE_TEMPERATURE

        logger.info(f"Claude client initialized with model: {self.model}")

    def ask_question(
        self,
        question: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """
        Ask Claude a question about broadcasting/streaming.

        Args:
            question: The user's question
            system_prompt: Optional custom system prompt (uses default if not provided)
            max_tokens: Optional override for max tokens
            temperature: Optional override for temperature

        Returns:
            Claude's response as a string

        Raises:
            APIError: If there's an error with the API request
        """
        system_prompt = system_prompt or BROADCASTING_EXPERT_SYSTEM_PROMPT
        max_tokens = max_tokens or self.max_tokens
        temperature = temperature or self.temperature

        try:
            logger.info(f"Sending question to Claude: {question[:100]}...")

            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": question
                    }
                ]
            )

            # Extract text from response
            answer = response.content[0].text

            logger.info(f"Received response from Claude ({len(answer)} chars)")
            logger.debug(f"Full response: {answer}")

            return answer

        except RateLimitError as e:
            logger.error(f"Rate limit exceeded: {e}")
            raise
        except APIConnectionError as e:
            logger.error(f"Connection error: {e}")
            raise
        except APIError as e:
            logger.error(f"API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise

    def ask_with_context(
        self,
        question: str,
        conversation_history: list[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Ask Claude a question with conversation history for context.

        Args:
            question: The user's question
            conversation_history: List of previous messages [{"role": "user"|"assistant", "content": "..."}]
            system_prompt: Optional custom system prompt

        Returns:
            Claude's response as a string
        """
        system_prompt = system_prompt or BROADCASTING_EXPERT_SYSTEM_PROMPT

        # Add current question to history
        messages = conversation_history + [{"role": "user", "content": question}]

        try:
            logger.info(f"Sending question with {len(conversation_history)} previous messages")

            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system_prompt,
                messages=messages
            )

            answer = response.content[0].text
            logger.info(f"Received contextual response from Claude ({len(answer)} chars)")

            return answer

        except Exception as e:
            logger.error(f"Error in contextual question: {e}")
            raise

    def generate_twitter_response(
        self,
        tweet_text: str,
        max_length: int = 280
    ) -> str:
        """
        Generate a concise response suitable for Twitter.

        Args:
            tweet_text: The tweet to respond to
            max_length: Maximum character length (default 280 for Twitter)

        Returns:
            A concise response suitable for Twitter
        """
        twitter_prompt = f"""{BROADCASTING_EXPERT_SYSTEM_PROMPT}

IMPORTANT: Your response MUST be {max_length} characters or less to fit in a Twitter reply.
Be concise, helpful, and direct. Focus on the most important information."""

        try:
            response = self.ask_question(
                tweet_text,
                system_prompt=twitter_prompt,
                max_tokens=200  # Shorter for Twitter responses
            )

            # Truncate if needed (with ellipsis)
            if len(response) > max_length:
                response = response[:max_length - 3] + "..."

            return response

        except Exception as e:
            logger.error(f"Error generating Twitter response: {e}")
            raise

    def score_relevance(self, question: str) -> float:
        """
        Score how relevant a question is to broadcasting/streaming (0.0 to 1.0).

        Args:
            question: The question to evaluate

        Returns:
            Confidence score between 0.0 and 1.0
        """
        scoring_prompt = """You are evaluating whether a question is related to live broadcasting,
TV streaming, or related technologies. Respond with ONLY a number between 0.0 and 1.0, where:
- 1.0 = Definitely about broadcasting/streaming
- 0.5 = Somewhat related
- 0.0 = Not related at all

Consider these topics as relevant:
- Streaming platforms (Twitch, YouTube, etc.)
- Broadcasting software (OBS, vMix, etc.)
- Encoding, codecs, protocols
- Stream quality, bitrate, settings
- Hardware (capture cards, cameras)
- Technical issues with streaming

Question to evaluate: {question}

Respond with ONLY a number (e.g., 0.8):"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=10,
                temperature=0.3,
                system=scoring_prompt.format(question=question),
                messages=[{"role": "user", "content": "Score this question"}]
            )

            score_text = response.content[0].text.strip()
            score = float(score_text)

            # Clamp between 0 and 1
            score = max(0.0, min(1.0, score))

            logger.info(f"Relevance score for question: {score}")
            return score

        except ValueError:
            logger.warning(f"Could not parse score, defaulting to 0.5")
            return 0.5
        except Exception as e:
            logger.error(f"Error scoring relevance: {e}")
            return 0.0
