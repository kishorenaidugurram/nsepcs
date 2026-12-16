#!/bin/bash

# NSE PCS Scanner - Telegram Setup Script

echo "=================================================="
echo "NSE F&O PCS Scanner - Telegram Setup"
echo "=================================================="
echo ""

# Check if environment variables are already set
if [ -n "$TELEGRAM_BOT_TOKEN" ]; then
    echo "✅ TELEGRAM_BOT_TOKEN is already set"
else
    echo "❌ TELEGRAM_BOT_TOKEN is not set"
    echo ""
    echo "Enter your Telegram Bot Token (get from @BotFather):"
    echo "Format: 123456789:ABCDefGhIjklmnoPQRStuvwxyzABCDEf"
    read -r TELEGRAM_BOT_TOKEN

    if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
        echo "❌ No token provided. Exiting."
        exit 1
    fi

    export TELEGRAM_BOT_TOKEN
    echo "✅ TELEGRAM_BOT_TOKEN saved"
fi

if [ -n "$TELEGRAM_CHAT_ID" ]; then
    echo "✅ TELEGRAM_CHAT_ID is already set"
else
    echo "❌ TELEGRAM_CHAT_ID is not set"
    echo ""
    echo "Enter your Telegram Chat ID:"
    echo "Get this from @userinfobot or see TELEGRAM_SETUP.md"
    read -r TELEGRAM_CHAT_ID

    if [ -z "$TELEGRAM_CHAT_ID" ]; then
        echo "❌ No chat ID provided. Exiting."
        exit 1
    fi

    export TELEGRAM_CHAT_ID
    echo "✅ TELEGRAM_CHAT_ID saved"
fi

echo ""
echo "=================================================="
echo "Testing Telegram Connection..."
echo "=================================================="

# Create a simple test script
cat > /tmp/telegram_test.py << 'EOF'
import os
import requests

bot_token = os.environ.get('TELEGRAM_BOT_TOKEN')
chat_id = os.environ.get('TELEGRAM_CHAT_ID')

if not bot_token or not chat_id:
    print("❌ Credentials not set")
    exit(1)

try:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        'chat_id': chat_id,
        'text': '🤖 NSE PCS Scanner is configured and working!',
        'parse_mode': 'HTML'
    }

    response = requests.post(url, data=payload, timeout=10)

    if response.status_code == 200:
        print("✅ Successfully sent test message to Telegram!")
        print("🎉 Your scanner is ready to use!")
    else:
        print(f"❌ Failed: {response.status_code}")
        print(f"Response: {response.text}")
except Exception as e:
    print(f"❌ Error: {str(e)}")
    print("Check your credentials and network connection")
EOF

python /tmp/telegram_test.py

echo ""
echo "=================================================="
echo "Setup Complete!"
echo "=================================================="
echo ""
echo "To run the scanner:"
echo "  python run_scan_demo.py          (demo with sample data)"
echo "  python run_scan_and_telegram.py  (real data - requires network)"
echo ""
echo "To make credentials persistent, add to ~/.bashrc:"
echo "  export TELEGRAM_BOT_TOKEN=\"$TELEGRAM_BOT_TOKEN\""
echo "  export TELEGRAM_CHAT_ID=\"$TELEGRAM_CHAT_ID\""
echo ""
