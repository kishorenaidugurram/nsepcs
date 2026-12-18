# NSE F&O Scanner - Telegram Integration Setup

## Overview

The NSE F&O Stock Scanner can automatically send daily stock screening results to your Telegram chat. This guide explains how to set it up.

## Prerequisites

- A Telegram account
- Access to @BotFather on Telegram
- The scanner scripts (`run_scanner_demo.py` or `run_scanner.py`)

## Step 1: Create a Telegram Bot

1. Open Telegram and search for `@BotFather`
2. Start a conversation with BotFather
3. Send the command: `/newbot`
4. Follow the prompts:
   - Give your bot a name (e.g., "NSE PCS Scanner")
   - Give your bot a username (e.g., "nse_pcs_scanner_bot")
5. BotFather will return a **Bot Token** that looks like:
   ```
   123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi
   ```
6. **Save this token** - you'll need it later

## Step 2: Get Your Chat ID

### Option A: Create a Private Group (Recommended for Privacy)

1. Create a new Telegram group
2. Add your bot to the group (@nse_pcs_scanner_bot or whatever username you chose)
3. Send a test message in the group: `/getid` (or any message)
4. Use this script to find your Chat ID:

```bash
# Replace TOKEN with your bot token
TOKEN="YOUR_BOT_TOKEN"
# Check the group for recent messages - the chat_id will be in the response
curl "https://api.telegram.org/bot$TOKEN/getUpdates"
```

Look for `"chat":{"id":` - the number after that is your **Chat ID**

### Option B: Direct Message to Bot

1. Send a message to your bot
2. Use the script above to get your Chat ID from the response

## Step 3: Set Environment Variables

Set the following environment variables on your system:

```bash
export TELEGRAM_BOT_TOKEN="123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"
export TELEGRAM_CHAT_ID="-1001234567890"
```

### For Scheduled Tasks (Cron)

Add these variables to your crontab or scheduler configuration:

```bash
# In your crontab entry:
0 9 * * 1-5 export TELEGRAM_BOT_TOKEN="YOUR_TOKEN" && export TELEGRAM_CHAT_ID="YOUR_CHAT_ID" && cd /home/user/nsepcs && python3 run_scanner_simple.py
```

### For Claude Code Routine/Scheduled Tasks

Set as environment variables in your Claude Code settings or the task configuration.

## Step 4: Test the Setup

Run the scanner with credentials:

```bash
python3 run_scanner_demo.py
```

If Telegram credentials are detected, it will attempt to send a test message.

## Available Scanner Scripts

### 1. `run_scanner_demo.py` (Recommended for Testing)
- Uses sample data (no network requests)
- Perfect for testing Telegram setup
- Always works, no external dependencies beyond requests

**Usage:**
```bash
python3 run_scanner_demo.py
```

### 2. `run_scanner_simple.py` (Requires Market Data)
- Fetches real data from Yahoo Finance
- Sends actual market screening results
- Requires internet connectivity and market data sources

**Usage:**
```bash
python3 run_scanner_simple.py
```

### 3. `run_scanner.py` (Full-Featured, Requires All Dependencies)
- Full technical analysis with all indicators
- Requires `ta` library and other dependencies
- Best when deployed in production environment with all packages

**Usage:**
```bash
python3 run_scanner.py
```

## Telegram Message Format

The scanner sends well-formatted messages like:

```
📊 NSE F&O Scanner Results
⏰ 2026-12-18 09:06 IST

✨ Found 8 qualifying stocks

1. INFY ➡️ 🟢 HIGH
   Score: 91 | RSI: 51.3 | Vol: 1.4x
   Price: ₹2400.00 | 5D: +0.50%

[... more stocks ...]

📊 Summary Stats:
   • Avg Score: 75/100
   • Avg RSI: 57.1
   • Avg Volume: 2.2x
   • Uptrend: 6/8
```

## Troubleshooting

### "403 Forbidden" Error
- **Cause**: Telegram credentials not found
- **Solution**: Make sure environment variables are set correctly
- **Check**: Run `echo $TELEGRAM_BOT_TOKEN` and `echo $TELEGRAM_CHAT_ID`

### "Connection Error"
- **Cause**: Network issue or proxy blocking Telegram
- **Solution**: Check your internet connection and firewall settings

### Bot Not Responding
- **Cause**: Bot token is invalid or expired
- **Solution**: Create a new bot with @BotFather and get a new token

### Message Not Received
- **Cause**: Wrong Chat ID or bot not added to group
- **Solution**: Verify Chat ID and ensure bot is a member of the group

## Scheduling Daily Scans

### Using Cron (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Add this line to run daily at 9:30 AM IST (04:00 UTC)
30 4 * * 1-5 export TELEGRAM_BOT_TOKEN="YOUR_TOKEN" && export TELEGRAM_CHAT_ID="YOUR_CHAT_ID" && cd /home/user/nsepcs && python3 run_scanner_demo.py >> /tmp/scanner.log 2>&1
```

### Using Windows Task Scheduler

1. Create a batch file `run_scanner.bat`:
```batch
@echo off
set TELEGRAM_BOT_TOKEN=YOUR_TOKEN
set TELEGRAM_CHAT_ID=YOUR_CHAT_ID
cd C:\path\to\nsepcs
python run_scanner_demo.py >> C:\logs\scanner.log 2>&1
```

2. Create a scheduled task to run this batch file at desired time

### Using Claude Code Routine

Set up a routine in Claude Code to run the scanner:
```
routine:
  trigger: "daily at 9:30 AM IST"
  action: "python3 /home/user/nsepcs/run_scanner_demo.py"
  environment:
    TELEGRAM_BOT_TOKEN: "YOUR_TOKEN"
    TELEGRAM_CHAT_ID: "YOUR_CHAT_ID"
```

## Results Storage

Scan results are automatically saved to:
```
/tmp/claude-0/-home-user-nsepcs/cdb23b8f-0b9d-531c-8a1f-8c608a96dbc0/scratchpad/scan_results_YYYYMMDD_HHMMSS.json
```

Each file contains:
- Stock symbols
- Quality scores
- RSI values
- Volume ratios
- Current prices
- Trend information
- 5-day price changes

## Security Considerations

1. **Never share your Bot Token publicly**
   - Treat it like a password
   - Don't commit it to git

2. **Use environment variables**
   - Don't hardcode credentials in scripts
   - Use `.env` files with proper permissions

3. **Secure your Chat ID**
   - Keep group/chat IDs confidential
   - Don't screenshot messages with IDs

## Support & Troubleshooting

For issues:
1. Check the logs: Check output in task scheduler or cron logs
2. Run in demo mode: `python3 run_scanner_demo.py` (always works)
3. Verify credentials: `env | grep TELEGRAM`
4. Test bot: Send a message directly to your bot on Telegram

## Example: Complete Setup Script

```bash
#!/bin/bash

# Save this as setup_telegram.sh

# 1. Get bot token from user
read -p "Enter your Telegram Bot Token: " BOT_TOKEN

# 2. Get chat ID from user  
read -p "Enter your Telegram Chat ID: " CHAT_ID

# 3. Set environment variables
export TELEGRAM_BOT_TOKEN="$BOT_TOKEN"
export TELEGRAM_CHAT_ID="$CHAT_ID"

# 4. Test the setup
echo "Testing setup..."
python3 /home/user/nsepcs/run_scanner_demo.py

echo ""
echo "✅ Setup complete!"
echo ""
echo "To make these variables persistent, add to ~/.bashrc or ~/.zshrc:"
echo "export TELEGRAM_BOT_TOKEN='$BOT_TOKEN'"
echo "export TELEGRAM_CHAT_ID='$CHAT_ID'"
```

## Next Steps

1. Create a Telegram bot (@BotFather)
2. Get your Chat ID
3. Set environment variables
4. Test with `run_scanner_demo.py`
5. Set up scheduling
6. Enjoy daily stock screening results on Telegram!

---

For more information about the NSE F&O Scanner, see [README.md](README.md)
