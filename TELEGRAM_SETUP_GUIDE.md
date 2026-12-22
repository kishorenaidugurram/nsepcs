# NSE F&O PCS Scanner - Telegram Integration Setup Guide

## Overview
This guide will help you set up automated daily stock scanning with Telegram notifications.

## Prerequisites
- Python 3.8+
- Telegram Bot Token (from BotFather)
- Telegram Chat ID (your personal Telegram ID or group chat ID)
- Network access to Yahoo Finance or NSE data sources

## Step 1: Create a Telegram Bot

1. Open Telegram and search for `@BotFather`
2. Send `/start` command
3. Send `/newbot` command
4. Follow the prompts to name your bot
5. BotFather will provide you with a **Bot Token** (looks like: `123456789:ABCDEfghijklmnopqrstuvwxyz`)
6. Save this token - you'll need it later

## Step 2: Get Your Telegram Chat ID

Option A - Direct Message:
1. Search for `@userinfobot` in Telegram
2. Send `/start` command
3. The bot will show your **User ID**
4. This is your Chat ID

Option B - Group Chat:
1. Add your bot to the group chat
2. Send a message in the group: `/start`
3. Check bot responses to find the chat ID

## Step 3: Set Environment Variables

### Option A: Set Permanently (Recommended)

Add to your shell profile (`~/.bashrc`, `~/.zshrc`, or `.env` file):
```bash
export TELEGRAM_BOT_TOKEN="your_bot_token_here"
export TELEGRAM_CHAT_ID="your_chat_id_here"
```

### Option B: Set for Current Session
```bash
export TELEGRAM_BOT_TOKEN="123456789:ABCDEfghijklmnopqrstuvwxyz"
export TELEGRAM_CHAT_ID="987654321"
```

### Option C: Create .env file
Create a `.env` file in the project directory:
```
TELEGRAM_BOT_TOKEN=123456789:ABCDEfghijklmnopqrstuvwxyz
TELEGRAM_CHAT_ID=987654321
```

Then source it:
```bash
source .env
```

## Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

If `ta` library has build issues, try:
```bash
pip install ta-lib
```

Or use the simplified scanner that doesn't require it:
```bash
# Just install these
pip install yfinance pandas numpy pytz requests scipy scikit-learn beautifulsoup4 plotly
```

## Step 5: Run the Scanner

### Option A: Full Scanner (Requires ta library)
```bash
python run_scan_telegram.py
```

### Option B: Simplified Scanner (No ta dependency)
```bash
python simple_scan.py
```

### Option C: Streamlit Web App
```bash
streamlit run streamlit_app.py
```

## Step 6: Set Up Automated Daily Runs

### Using Cron (Linux/Mac)

1. Edit crontab:
```bash
crontab -e
```

2. Add this line to run at 9:30 AM IST every weekday:
```bash
30 9 * * 1-5 cd /path/to/nsepcs && TELEGRAM_BOT_TOKEN="your_token" TELEGRAM_CHAT_ID="your_id" python simple_scan.py
```

Or for 10:00 AM:
```bash
0 10 * * 1-5 cd /path/to/nsepcs && source ~/.env && python simple_scan.py
```

3. View your cron jobs:
```bash
crontab -l
```

### Using Task Scheduler (Windows)

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger to run on schedule (daily, 9:30 AM)
4. Set action to run script:
```
Program: C:\Python\python.exe
Arguments: simple_scan.py
Start in: C:\path\to\nsepcs
```
5. Add environment variables in the action properties

### Using GitHub Actions (Recommended for Cloud)

1. Create `.github/workflows/daily-scan.yml`:
```yaml
name: Daily PCS Scan

on:
  schedule:
    # Run every weekday at 9:30 AM IST (4:00 AM UTC)
    - cron: '0 4 * * 1-5'

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      
      - name: Install dependencies
        run: pip install -r requirements.txt
      
      - name: Run scanner
        env:
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
        run: python simple_scan.py
```

2. Add secrets to GitHub:
   - Go to Settings > Secrets
   - Add `TELEGRAM_BOT_TOKEN`
   - Add `TELEGRAM_CHAT_ID`

## Filter Configuration

The scanner uses these default filters:
- **RSI Range:** 30-75 (momentum indicator)
- **ADX Minimum:** 20 (trend strength)
- **Minimum Volume:** 1.2x average
- **Pattern Strength:** 65% minimum
- **Lookback Period:** 20 days

Modify `DEFAULT_CONFIG` in the script to change filters.

## Troubleshooting

### No stocks found
- Adjust RSI range (try 25-80)
- Lower ADX minimum (try 15)
- Reduce pattern strength minimum (try 55)
- Check market hours (scan during trading hours)

### Telegram message not sending
1. Verify Bot Token is correct
2. Verify Chat ID is correct
3. Test with @BotFather: `/mybots` > select bot > check if active
4. Try sending manual message first:
```bash
curl -X POST "https://api.telegram.org/bot{BOT_TOKEN}/sendMessage" \
  -d "chat_id={CHAT_ID}" \
  -d "text=Test message"
```

### Yahoo Finance connection errors
- Check internet connection
- Try running during market hours
- Yahoo Finance may rate limit - wait and retry
- Use alternative data source if needed

### Python dependency issues
- Use virtual environment: `python -m venv venv && source venv/bin/activate`
- Upgrade pip: `pip install --upgrade pip`
- Clear cache: `pip cache purge`

## Sample Output

When scan completes, you'll receive a Telegram message like:

```
📊 NSE F&O PCS Scanner Results
⏰ 2024-12-22 10:15 IST

✅ Found 5 stocks meeting criteria

Top Performers:
1. RELIANCE
   Price: ₹2,650.50 | Strength: 87%
   RSI: 65 | Volume: 1.8x
   Pattern: Breakout

2. INFY
   Price: ₹2,250.75 | Strength: 82%
   RSI: 62 | Volume: 1.5x
   Pattern: Support Test
...
```

## Advanced Configuration

### Custom Telegram Message Format
Edit the `format_telegram_message()` function to customize the message layout.

### Different Stock Universe
- For F&O stocks only: Use `COMPLETE_NSE_FO_UNIVERSE`
- For specific sectors: Create filtered stock lists
- For custom stocks: Modify the stock list in the config

### Additional Filters
Add technical indicators like:
- MACD confirmation
- Bollinger Bands
- Moving average alignment
- Volume profile
- Delivery percentage

## Safety Notes

⚠️ **Important:**
- This scanner is for educational purposes only
- Not financial advice - always do your own research
- Test on paper trading first before live trading
- Use proper risk management
- Never share bot tokens or chat IDs publicly
- Keep credentials in `.env` file (add to `.gitignore`)

## Next Steps

1. Test locally first: `python simple_scan.py`
2. Verify Telegram integration: Check if message arrives
3. Set up automated schedule (cron/GitHub Actions)
4. Monitor results for a week
5. Adjust filters based on results
6. Document your trading rules

## Support

For issues:
1. Check this guide's Troubleshooting section
2. Review the script's output logs
3. Test individual components
4. Check Telegram API documentation
5. Review Yahoo Finance data availability

---

**Happy Trading! 📈**
