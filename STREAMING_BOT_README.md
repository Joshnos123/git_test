# 🎥 Streaming Expert Bot

An AI-powered bot that serves as a subject matter expert in live broadcasting and TV streaming technologies. Built with Anthropic's Claude API.

## 🌟 Features

### Phase 1: Core Bot (✅ Completed)
- **Expert Knowledge**: Comprehensive understanding of streaming technologies, protocols, platforms, and troubleshooting
- **Interactive CLI**: User-friendly command-line interface for asking questions
- **Conversation Context**: Maintains conversation history for multi-turn interactions
- **Database Logging**: Tracks all interactions and statistics
- **Configurable**: Easily customizable via environment variables
- **Error Handling**: Robust error handling and logging

### Phase 2: Twitter Integration (🚧 Coming Soon)
- Proactive Twitter monitoring for streaming-related questions
- Intelligent filtering and relevance scoring
- Automated helpful responses
- Rate limiting and spam prevention

## 📋 Table of Contents
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)

## 🚀 Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)
- An Anthropic API key ([Get one here](https://console.anthropic.com/))

### Step 1: Clone the Repository
```bash
git clone <your-repo-url>
cd git_test
```

### Step 2: Create Virtual Environment (Recommended)
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your Anthropic API key
# Required: ANTHROPIC_API_KEY=your_key_here
nano .env  # or use your preferred editor
```

## ⚡ Quick Start

### Run the Interactive CLI
```bash
python3 streaming_bot/cli.py
```

You'll see a welcome screen:
```
======================================================================
                     🎥  STREAMING EXPERT BOT  🎥
======================================================================

Your AI assistant for broadcasting and streaming questions!

Topics: OBS, RTMP, encoding, streaming platforms, troubleshooting, etc.

Commands:
  - Type your question and press Enter
  - 'stats' - View bot statistics
  - 'history' - View recent questions
  - 'clear' - Clear conversation history
  - 'help' - Show this help message
  - 'quit' or 'exit' - Exit the bot

======================================================================
```

### Example Questions

Try asking questions like:
- "What's the best bitrate for 1080p streaming on Twitch?"
- "How do I fix dropped frames in OBS?"
- "What's the difference between RTMP and HLS?"
- "My stream has audio sync issues, how can I fix this?"
- "What encoder settings should I use for YouTube Live?"

## ⚙️ Configuration

All configuration is done via the `.env` file. See `.env.example` for all available options.

### Essential Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | **Required.** Your Claude API key | - |
| `CLAUDE_MODEL` | Claude model to use | `claude-sonnet-4-5-20250929` |
| `CLAUDE_MAX_TOKENS` | Max tokens per response | `2000` |
| `CLAUDE_TEMPERATURE` | Response creativity (0.0-1.0) | `0.7` |

### Bot Behavior

| Variable | Description | Default |
|----------|-------------|---------|
| `MAX_RESPONSES_PER_HOUR` | Twitter rate limit | `10` |
| `MIN_CONFIDENCE_SCORE` | Min score to respond (0.0-1.0) | `0.7` |
| `BOT_SIGNATURE` | Signature added to responses | `🤖 Broadcast Bot` |

### Database & Logging

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_PATH` | SQLite database location | `data/bot_database.db` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `LOG_FILE` | Log file location | `logs/streaming_bot.log` |

## 💡 Usage

### CLI Commands

While in the interactive CLI:

- **Ask a question**: Just type your question and press Enter
- **`stats`**: View bot usage statistics
- **`history`**: View your recent questions
- **`clear`**: Clear conversation history (start fresh)
- **`help`**: Show help message
- **`quit`** or **`exit`**: Exit the bot

### Python API Usage

You can also use the bot programmatically:

```python
from streaming_bot.core.claude_client import ClaudeClient
from streaming_bot.config import config

# Initialize client
client = ClaudeClient()

# Ask a question
response = client.ask_question("What is RTMP?")
print(response)

# Score relevance of a question
score = client.score_relevance("How do I stream to Twitch?")
print(f"Relevance: {score}")

# Generate a Twitter-length response
tweet_response = client.generate_twitter_response(
    "Help! My stream keeps dropping frames!",
    max_length=280
)
print(tweet_response)
```

### Database Usage

```python
from streaming_bot.utils.database import BotDatabase

# Initialize database
db = BotDatabase()

# Get statistics
stats = db.get_statistics()
print(f"Total interactions: {stats['total_cli_interactions']}")

# Get recent interactions
recent = db.get_recent_interactions(limit=10)
for interaction in recent:
    print(f"Q: {interaction['question']}")
    print(f"A: {interaction['response']}")

# Check if we've responded to a tweet
has_responded = db.has_responded_to_tweet("tweet_id_123")

db.close()
```

## 📁 Project Structure

```
git_test/
├── streaming_bot/
│   ├── __init__.py           # Package initialization
│   ├── config.py             # Configuration management
│   ├── cli.py                # CLI interface (main entry point)
│   ├── core/                 # Core bot functionality
│   │   ├── __init__.py
│   │   ├── claude_client.py  # Claude API integration
│   │   └── prompts.py        # System prompts and templates
│   ├── twitter/              # Twitter integration (Phase 2)
│   │   └── __init__.py
│   └── utils/                # Utility modules
│       ├── __init__.py
│       ├── database.py       # SQLite database management
│       └── logger.py         # Logging configuration
├── tests/                    # Test files
├── data/                     # Database storage (created on first run)
├── logs/                     # Log files (created on first run)
├── requirements.txt          # Python dependencies
├── .env.example              # Example environment variables
├── .env                      # Your environment variables (not in git)
└── STREAMING_BOT_README.md   # This file
```

## 🛠️ Development

### Running Tests
```bash
# Install dev dependencies
pip install pytest black flake8 mypy

# Run tests (when implemented)
pytest tests/

# Format code
black streaming_bot/

# Lint code
flake8 streaming_bot/

# Type checking
mypy streaming_bot/
```

### Adding New Features

The bot is designed to be modular and extensible:

1. **Custom prompts**: Edit `streaming_bot/core/prompts.py`
2. **New commands**: Modify `streaming_bot/cli.py`
3. **Database schema**: Update `streaming_bot/utils/database.py`
4. **Configuration**: Add to `streaming_bot/config.py` and `.env.example`

## 🐛 Troubleshooting

### "ANTHROPIC_API_KEY is required"
- Make sure you've created a `.env` file (copy from `.env.example`)
- Add your API key: `ANTHROPIC_API_KEY=your_key_here`
- Verify the `.env` file is in the project root directory

### "Module not found" errors
- Ensure you've activated your virtual environment
- Run `pip install -r requirements.txt`
- Check your Python version (`python --version` should be 3.8+)

### Bot gives irrelevant answers
- The system prompt is optimized for streaming/broadcasting questions
- Try asking more specific questions
- Adjust `CLAUDE_TEMPERATURE` in `.env` (lower = more focused)

### Database errors
- The `data/` directory is created automatically on first run
- If issues persist, delete `data/bot_database.db` to start fresh
- Check file permissions

### Slow responses
- This is normal - Claude API calls take a few seconds
- Consider using a faster model (e.g., claude-haiku-4-20250514)
- Adjust `CLAUDE_MAX_TOKENS` to a lower value for shorter responses

## 🗺️ Roadmap

### ✅ Phase 1: Core Bot (COMPLETED)
- [x] Claude API integration
- [x] Broadcasting expert system prompt
- [x] Interactive CLI interface
- [x] Database logging
- [x] Configuration management
- [x] Error handling
- [x] Documentation

### 🚧 Phase 2: Twitter Reading (Next)
- [ ] Twitter API v2 integration
- [ ] Keyword monitoring
- [ ] Tweet filtering and scoring
- [ ] Relevance detection
- [ ] Dry-run mode (monitor without responding)

### 📅 Phase 3: Twitter Responding
- [ ] Automated tweet responses
- [ ] Duplicate detection
- [ ] Rate limiting
- [ ] Response queue management
- [ ] Analytics dashboard

### 🔮 Phase 4: Advanced Features
- [ ] Web API (FastAPI/Flask)
- [ ] Multi-platform support (Discord, Slack, etc.)
- [ ] Response caching
- [ ] A/B testing for response styles
- [ ] Advanced analytics
- [ ] Fine-tuning based on feedback

## 📊 Bot Capabilities

The bot is an expert in:

### Streaming Protocols
- RTMP, HLS, WebRTC, SRT, DASH, RTSP

### Platforms
- Twitch, YouTube Live, Facebook Live, Custom RTMP servers

### Software
- OBS Studio, vMix, Wirecast, XSplit, Streamlabs OBS, Ecamm Live

### Hardware
- Capture cards, encoders, cameras, audio equipment

### Technical Topics
- Video/audio codecs (H.264, H.265, AV1, AAC, Opus)
- Encoding settings and optimization
- Bitrate calculation
- Latency reduction
- CDN and delivery
- Multi-camera setups
- Troubleshooting

## 📄 License

[Add your license here]

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues.

## 📧 Contact

[Add your contact information here]

## 🙏 Acknowledgments

- Built with [Anthropic's Claude API](https://www.anthropic.com/)
- Inspired by the broadcasting and streaming community

---

**Made with ❤️ for streamers, broadcasters, and content creators**
