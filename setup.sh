#!/bin/bash
set -e

echo "=== Job Autopilot v3 Setup ==="

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is required. Install from python.org"
    exit 1
fi

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create data directories
mkdir -p data/logs data/resumes

# Check for .env
if [ ! -f ".env" ]; then
    echo ""
    echo "=== IMPORTANT: Create your .env file ==="
    echo "Copy .env.example to .env and fill in your API keys:"
    echo "  cp .env.example .env"
    echo ""
    echo "Required keys:"
    echo "  APIFY_TOKEN        - Get from https://console.apify.com/account/integrations"
    echo "  ANTHROPIC_API_KEY   - Get from https://console.anthropic.com/settings/keys"
    echo "  TELEGRAM_BOT_TOKEN  - Create bot via @BotFather on Telegram"
    echo "  TELEGRAM_CHAT_ID    - Send /start to your bot, get chat_id from API"
    echo ""
fi

# Check for Gmail credentials
if [ ! -f "credentials.json" ]; then
    echo "=== IMPORTANT: Gmail OAuth Setup ==="
    echo "1. Go to https://console.cloud.google.com"
    echo "2. Create a project or select existing"
    echo "3. Enable Gmail API"
    echo "4. Create OAuth 2.0 credentials (Desktop app)"
    echo "5. Download credentials.json to this directory"
    echo ""
fi

echo "=== Setup complete ==="
echo ""
echo "Usage:"
echo "  source venv/bin/activate"
echo "  python -m src.main --phase scrape     # Find hiring posts"
echo "  python -m src.main --phase research   # Research companies"
echo "  python -m src.main --phase compose    # Draft emails"
echo "  python -m src.main --phase send       # Send emails"
echo "  python -m src.main --phase followup   # Send follow-ups"
echo "  python -m src.main --phase digest     # Telegram summary"
echo "  python -m src.main --phase check      # Check for replies"
echo "  python -m src.main --phase full       # Run full pipeline"
