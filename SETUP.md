# NSE F&O Stock Scanner with Telegram Integration

## Overview
This tool scans NSE F&O stocks for technical patterns and sends qualifying stocks to your Telegram chat.

## Network Requirements
⚠️ **Current Status**: The environment has restricted network access. Yahoo Finance API is blocked. 

## Setup Instructions

### Step 1: Set Telegram Credentials
You need a Telegram bot token and your chat ID.

**Get Telegram Credentials:**
```bash
python3 setup_telegram.py
```

This will guide you to:
1. Create a bot with @BotFather
2. Get your Chat ID from the bot

**Manual Setup:**
```bash
# Option 1: Set environment variables
export TELEGRAM_BOT_TOKEN="your_bot_token_here"
export TELEGRAM_CHAT_ID="your_chat_id_here"

# Option 2: Create .env file
# Create /home/user/nsepcs/.env with:
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

### Step 2: Run the Scanner

**Quick Test (Demo Mode):**
```bash
cd /home/user/nsepcs
python3 scan_and_send.py
```

**With Environment Variables:**
```bash
export TELEGRAM_BOT_TOKEN="your_token"
export TELEGRAM_CHAT_ID="your_id"
python3 scan_and_send.py
```

### Step 3: Set Up as Scheduled Task

**For recurring scans:**
```bash
# Edit cron job
crontab -e

# Add this line to run scan daily at 3:30 PM IST
30 15 * * * cd /home/user/nsepcs && source .env && python3 scan_and_send.py >> /var/log/nse_scanner.log 2>&1
```

## Network Issues & Solutions

### Issue: "HTTP 403" from Yahoo Finance
The environment blocks direct access to Yahoo Finance. 

**Solutions:**
1. **Use NSE Official API** (Recommended)
   - Modify `scan_and_send.py` to use NSE's official data feed
   - Contact NSE for API access

2. **Use Alternative Data Sources**
   - AlphaVantage
   - Finnhub
   - Or any other API allowed by network policy

3. **On Local Machine**
   - Run this script on your local machine where there's no network restriction
   - Or use a different server with unrestricted internet

### Issue: Telegram credentials not set
Error: "Telegram credentials not configured"

**Solution:**
```bash
# Set environment variables
export TELEGRAM_BOT_TOKEN="xxxxxxxxxxxxxxxxxxxxxxxxxxxx"
export TELEGRAM_CHAT_ID="123456789"

# Or create .env file
echo "TELEGRAM_BOT_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxx" > /home/user/nsepcs/.env
echo "TELEGRAM_CHAT_ID=123456789" >> /home/user/nsepcs/.env
```

## Scan Criteria

The scanner looks for stocks meeting these criteria:
- ✓ RSI between 40-70 (healthy momentum)
- ✓ Above 20 & 50-day moving averages (bullish trend)
- ✓ Volume spike (1.5x average)
- ✓ Within 3% of recent 20-day high

Stocks must meet **at least 2 criteria** to qualify.

## Output Format

Telegram message shows:
```
NSE F&O Stock Scanner
2026-12-21 15:30 IST

Found 5 qualifying stocks:

1. RELIANCE
   💰 ₹2850.50 | 📈 RSI: 55 | Vol: 2.5x
   🎯 Score: 85% | 3/4 criteria

2. TCS
   💰 ₹3450.25 | 📈 RSI: 62 | Vol: 1.8x
   🎯 Score: 75% | 3/4 criteria

...
```

## Troubleshooting

### No stocks found
- Check market hours (9:15 AM - 3:30 PM IST)
- Verify data feed is working
- Adjust scan criteria in script

### Script hangs/slow
- Data fetching may be slow with network restrictions
- Increase timeout or reduce number of stocks

### Telegram message not sent
- Verify bot token is correct
- Verify chat ID is correct
- Check if bot is in your chat

## Support

For issues with:
- **Telegram**: @BotFather (Telegram)
- **NSE Data**: Contact NSE
- **Script Issues**: Modify `scan_and_send.py`
