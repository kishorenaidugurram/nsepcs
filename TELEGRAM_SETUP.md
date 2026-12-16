# NSE F&O PCS Scanner - Telegram Integration Setup

## Overview
The scanner can automatically send filtered stock results to your Telegram chat. This guide explains how to set it up.

## Step 1: Create a Telegram Bot

1. Open Telegram and search for **@BotFather**
2. Send the message: `/start`
3. Send: `/newbot`
4. Choose a name for your bot (e.g., "NSE PCS Scanner")
5. Choose a username for your bot (e.g., "nse_pcs_scanner_bot")
6. **Copy the API token** provided (looks like: `123456789:ABCDefGhIjklmnoPQRStuvwxyzABCDEf`)

## Step 2: Get Your Chat ID

1. Search for **@userinfobot** in Telegram
2. Send: `/start`
3. The bot will reply with your User ID
4. Copy this ID (it's a number, e.g., `123456789`)

**Alternative Method:**
1. Create a private group and add your bot to it
2. Send a message in the group
3. Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
4. Replace `<YOUR_BOT_TOKEN>` with your actual token
5. Look for `"chat":{"id":` to find your chat ID

## Step 3: Configure Environment Variables

Set these environment variables on your system:

### Linux/Mac:
```bash
export TELEGRAM_BOT_TOKEN="123456789:ABCDefGhIjklmnoPQRStuvwxyzABCDEf"
export TELEGRAM_CHAT_ID="123456789"
```

### Windows (PowerShell):
```powershell
$env:TELEGRAM_BOT_TOKEN="123456789:ABCDefGhIjklmnoPQRStuvwxyzABCDEf"
$env:TELEGRAM_CHAT_ID="123456789"
```

### Persistent Configuration:
Save these in a `.env` file or in your system's environment variables for persistence.

## Step 4: Running the Scanner

### Demo Mode (with synthetic data - works immediately):
```bash
python run_scan_demo.py
```

### Real Data Mode (requires network access):
```bash
python run_scan_and_telegram.py
```

## Filter Configuration

Edit the `FILTER_CRITERIA` dictionary in the script to customize filtering:

```python
FILTER_CRITERIA = {
    'min_pattern_strength': 65,      # Minimum pattern strength (0-100)
    'min_confidence': 'MEDIUM',      # LOW, MEDIUM, or HIGH
    'min_rsi': 40,                   # Minimum RSI
    'max_rsi': 75,                   # Maximum RSI (avoid overbought)
    'min_adx': 20,                   # Minimum ADX (trend strength)
    'min_volume_ratio': 1.5,         # Minimum volume ratio vs average
}
```

## Stock Universe

Customize which stocks to scan by editing:

```python
TIER_1_STOCKS = ['RELIANCE.NS', 'TCS.NS', ...]  # Ultra liquid
TIER_2_STOCKS = ['KOTAKBANK.NS', 'AXISBANK.NS', ...]  # Highly liquid
```

## Scheduled Execution

### Using Cron (Linux/Mac):
```bash
# Edit crontab
crontab -e

# Add this line to run daily at 9:30 AM
30 9 * * * cd /home/user/nsepcs && python run_scan_and_telegram.py
```

### Using Windows Task Scheduler:
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger to your preferred time
4. Action: Start program: `python`
5. Arguments: `run_scan_and_telegram.py`
6. Start in: `C:\path\to\nsepcs`

## Telegram Message Format

You'll receive messages like:

```
📈 NSE F&O PCS SCANNER REPORT
Time: 2026-12-16 09:30:00
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 FILTER CRITERIA:
• Min Strength: 65%
• Min Confidence: MEDIUM
• RSI Range: 40-75
• Min ADX: 20
• Min Volume: 1.5x

✅ RESULTS: 6 Stocks Found
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

RELIANCE 🟢
Price: ₹2850.50
Pattern: Bullish Momentum
Strength: 78% | RSI: 62.5 | ADX: 28.3
Volume: 1.80x avg
```

Confidence indicators:
- 🟢 HIGH: Conservative strikes, higher probability
- 🟡 MEDIUM: Moderate strikes, balanced risk
- 🔴 LOW: Aggressive strikes, higher risk

## Troubleshooting

### "Telegram credentials not configured"
- Verify `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are set
- Test with: `echo $TELEGRAM_BOT_TOKEN`

### "Failed to send Telegram message"
- Check bot token and chat ID are correct
- Verify the bot has permission to send messages
- Try sending a manual message first through Telegram to test connectivity

### No stocks found
- Adjust filter criteria to be less strict
- Check market hours and data availability
- Verify network connectivity for data fetching

### "Network connection refused"
- The environment has restricted network access
- Use `run_scan_demo.py` for testing with synthetic data
- For production, ensure the bot has network access to Telegram API and financial data sources

## Security Notes

⚠️ **Important:**
- Never share your `TELEGRAM_BOT_TOKEN` publicly
- Don't commit credentials to git
- Use environment variables or `.env` files (add to `.gitignore`)
- The bot will only send to your configured chat ID
- Messages are encrypted in transit by Telegram

## Customization

### Modify Message Format:
Edit the `format_telegram_report()` and `format_stock_result()` functions in the script.

### Add More Stocks:
Add symbols to `TIER_1_STOCKS`, `TIER_2_STOCKS`, etc.

### Change Analysis Parameters:
Modify the technical indicator calculations in `analyze_stock()` function.

## Support

For issues:
1. Check that bot token and chat ID are correct
2. Verify network connectivity
3. Review filter criteria and adjust if needed
4. Check market hours (NSE operates 9:15 AM - 3:30 PM IST)

## Disclaimer

⚠️ **Educational Purpose Only**
- This tool is for learning and analysis only
- Not financial advice - do your own research
- Always consult with qualified financial advisors
- Options trading involves substantial risk
- Past performance doesn't guarantee future results
- Never risk more than you can afford to lose
