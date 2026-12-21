#!/usr/bin/env python3
"""
Setup script to configure Telegram bot credentials
"""

import os
import json
from pathlib import Path

def setup_telegram():
    """Interactive setup for Telegram credentials"""
    print("=" * 60)
    print("NSE F&O Scanner - Telegram Setup")
    print("=" * 60)
    print()

    print("To set up Telegram notifications, you need:")
    print("1. Telegram Bot Token (from @BotFather)")
    print("2. Your Telegram Chat ID\n")

    bot_token = input("Enter your Telegram Bot Token: ").strip()
    chat_id = input("Enter your Telegram Chat ID: ").strip()

    if not bot_token or not chat_id:
        print("❌ Both token and chat ID are required!")
        return False

    # Save to environment file
    env_file = Path.home() / '.nsepcs_env'
    with open(env_file, 'w') as f:
        f.write(f"export TELEGRAM_BOT_TOKEN={bot_token}\n")
        f.write(f"export TELEGRAM_CHAT_ID={chat_id}\n")

    print(f"\n✅ Credentials saved to: {env_file}")
    print("\nTo use them, run:")
    print(f"  source {env_file}")
    print("  python3 scan_and_send.py")

    # Also save to .env file in current directory
    env_local = Path('/home/user/nsepcs/.env')
    with open(env_local, 'w') as f:
        f.write(f"TELEGRAM_BOT_TOKEN={bot_token}\n")
        f.write(f"TELEGRAM_CHAT_ID={chat_id}\n")

    print(f"\n✅ Also saved to: {env_local}")

    return True

def get_chat_id():
    """Instructions for getting Telegram chat ID"""
    print("\n" + "=" * 60)
    print("How to get your Telegram Chat ID:")
    print("=" * 60)
    print("""
1. Create a bot:
   - Open Telegram and search for @BotFather
   - Send: /start
   - Send: /newbot
   - Follow instructions to create a bot
   - Copy the Bot Token

2. Get your Chat ID:
   - Add your bot to Telegram
   - Send a message to your bot
   - Visit: https://api.telegram.org/bot<BOT_TOKEN>/getUpdates
   - Replace <BOT_TOKEN> with your actual token
   - Look for "chat":{"id": YOUR_CHAT_ID}
   - Copy the chat ID

3. Keep these credentials safe!
""")

if __name__ == "__main__":
    get_chat_id()
    print("\nSetup Credentials?")
    choice = input("Continue with setup? (y/n): ").strip().lower()

    if choice == 'y':
        setup_telegram()
