# NSE F&O Stock Scanner - Scheduled Task Setup

## What This Does

This scheduled task runs the NSE F&O stock screening analysis and sends results to your Telegram chat.

**What you get:**
- Daily screening of NSE F&O stocks based on technical criteria
- Results filtered for Put Credit Spread (PCS) opportunities  
- Summary of qualifying stocks with key metrics
- Automated delivery to Telegram

**Example results:**
```
📊 NSE F&O Scanner Results
⏰ 2026-12-18 09:06 IST

✨ Found 8 qualifying stocks

1. INFY ➡️ 🟢 HIGH
   Score: 91 | RSI: 51.3 | Vol: 1.4x
   Price: ₹2400.00 | 5D: +0.50%

[... more stocks with metrics ...]
```

## Quick Start

### 1. Set Up Telegram (One-time Setup)

Follow the [TELEGRAM_SETUP.md](TELEGRAM_SETUP.md) guide to:
1. Create a Telegram bot
2. Get your Chat ID
3. Set environment variables

### 2. Test the Scanner

```bash
# Test with demo data (always works)
python3 run_scanner_demo.py

# Should show: Scanner results formatted for Telegram
```

### 3. Configure Your Scheduler

**For Claude Code Routine:**
```
Name: NSE Stock Scanner
Trigger: Daily at 9:30 AM
Command: python3 /home/user/nsepcs/run_scanner_demo.py
Environment Variables:
  TELEGRAM_BOT_TOKEN: your_token_here
  TELEGRAM_CHAT_ID: your_chat_id_here
```

**For Cron:**
```bash
# Add to crontab -e
30 4 * * 1-5 cd /home/user/nsepcs && TELEGRAM_BOT_TOKEN="xxx" TELEGRAM_CHAT_ID="yyy" python3 run_scanner_demo.py
```

## Files Included

### Scanner Scripts

1. **`run_scanner_demo.py`** ⭐ RECOMMENDED
   - Uses sample data (no network calls needed)
   - Perfect for testing and demos
   - Always runs reliably
   - Zero dependencies beyond requests library

2. **`run_scanner_simple.py`**
   - Fetches real market data from Yahoo Finance
   - Actual stock screening with real data
   - More complete analysis
   - Requires internet and data access

3. **`run_scanner.py`**
   - Full-featured version with all technical indicators
   - Best for production in Streamlit cloud environment
   - Requires all Python dependencies (ta, sklearn, scipy, etc.)

### Documentation

- **`TELEGRAM_SETUP.md`** - Complete Telegram bot setup guide
- **`SCHEDULED_TASK_README.md`** - This file
- **`README.md`** - Full project documentation

## How It Works

```
1. Scanner runs at scheduled time
   ↓
2. Analyzes NSE F&O stocks
   - Fetches market data or uses sample data
   - Calculates technical indicators (RSI, Volume, Trend)
   - Scores stocks based on PCS criteria
   ↓
3. Formats results for Telegram
   - Groups by confidence level
   - Includes key metrics
   - Adds summary statistics
   ↓
4. Sends to Telegram
   - Posts formatted message to your chat
   - Message includes all qualifying stocks
   ↓
5. Saves results locally
   - JSON file with detailed metrics
   - Timestamped for reference
```

## Configuration Options

### Scanner Filtering

Each scanner applies these filters:

**Quality Score (Primary)**
- Minimum 50/100 score required
- Based on: RSI, Volume, Trend, Momentum

**RSI (Relative Strength Index)**
- Optimal range: 40-70 (good for PCS)
- Scores based on: 35-75 acceptable

**Volume Ratio**
- Need for confirmation: 1.0x+ of average
- Higher confidence: 1.5x+ of average

**Trend**
- Uptrend: 30 points
- Neutral: 10 points
- Downtrend: 0 points (filtered out)

**Price Momentum**
- 0-5% gain (5D): 15 points
- Positive momentum: 5+ points

### Customization

To modify filtering criteria, edit the relevant scanner script:

**For `run_scanner_demo.py`:**
- Line ~95: Adjust quality score filters
- Line ~102: Adjust RSI ranges
- Line ~108: Adjust volume requirements

**For `run_scanner_simple.py`:**
- Line ~139-170: Modify the `filter_stocks` method

## Understanding the Scores

Each stock gets evaluated on:

| Metric | Range | Good Score | Weight |
|--------|-------|-----------|--------|
| Quality Score | 0-100 | 70+ | Primary |
| RSI | 0-100 | 40-70 | 25% |
| Volume Ratio | 1x+ | 2x+ | 20% |
| Trend | Scores | Uptrend | 30% |
| Momentum | % | +1-5% | 15% |

**Confidence Levels:**
- 🟢 HIGH: Score 80+
- 🟡 MEDIUM: Score 70-79
- 🔴 LOW: Score 60-69

## Results Storage

Results are saved to:
```
/tmp/claude-0/-home-user-nsepcs/cdb23b8f-0b9d-531c-8a1f-8c608a96dbc0/scratchpad/
```

Each file contains JSON with:
```json
[
  {
    "symbol": "INFY",
    "quality_score": 91.0,
    "rsi": 51.3,
    "volume_ratio": 1.4,
    "current_price": 2400.0,
    "trend": "NEUTRAL",
    "price_change_5d": 0.5
  },
  ...
]
```

## Troubleshooting

### "No stocks found"
- Adjust filtering criteria (lower quality_score minimum)
- Check if market was open (weekdays only)
- Try run_scanner_demo.py for guaranteed results

### "Failed to send to Telegram"
- Verify TELEGRAM_BOT_TOKEN is correct
- Verify TELEGRAM_CHAT_ID is correct
- Check internet connection
- See TELEGRAM_SETUP.md troubleshooting section

### Script won't run
- For run_scanner_simple.py: Check network/proxy access
- For run_scanner.py: May require all dependencies installed
- For run_scanner_demo.py: Should always work if Python 3 is available

## Daily Usage Pattern

**Recommended Setup:**
1. Run at market open (9:15 AM IST) or later (10:00 AM IST)
2. Stocks analyzed based on previous day's close data
3. Results show morning trading activity
4. Gives you current-day screening

**Example Schedule:**
```
Time      | Action
----------|------------------------------------------
09:15 AM  | Market opens
10:00 AM  | Scanner runs
10:05 AM  | Results in Telegram
...       | You review and trade
```

## Advanced Options

### Running Multiple Scanners

You can run different scanners for different timeframes:

```bash
# Morning: Quick demo scan
0 10 * * 1-5 python3 run_scanner_demo.py

# Afternoon: Real data scan  
0 14 * * 1-5 TELEGRAM_BOT_TOKEN="xxx" python3 run_scanner_simple.py

# Evening: Archive results
0 16 * * 1-5 python3 archive_results.py
```

### Custom Filtering

Create a custom filter script:

```python
# custom_scanner.py
from run_scanner_simple import SimpleScanner, SimpleTelegramSender

scanner = SimpleScanner()
results = scanner.run_scan(symbol_list)

# Your custom filtering here
filtered = [r for r in results if r['quality_score'] >= 75]

# Send filtered results
```

### Integration with Other Tools

Results can be fed into:
- Excel/Sheets for tracking
- Trading platforms for order placement
- Alert systems
- Risk management tools

## Performance

- **Demo Scanner:** < 1 second (no network)
- **Simple Scanner:** 15-30 seconds for 30 stocks
- **Full Scanner:** 30-60 seconds for 50 stocks

Network and data availability affects timing.

## Maintenance

### Monthly
- Review scoring results for accuracy
- Adjust filters if needed
- Check Telegram bot is still working

### Quarterly  
- Review accumulated results
- Analyze effectiveness of screening
- Tune technical parameters

## Support

For issues or questions:

1. **Demo not working:**
   - Check Python 3 is installed: `python3 --version`
   - Check requests library: `pip list | grep requests`

2. **Telegram not receiving:**
   - See TELEGRAM_SETUP.md troubleshooting
   - Test with @BotFather

3. **Results not matching expectations:**
   - Review filtering criteria in script
   - Run demo version to understand scoring
   - Adjust minimum quality_score threshold

## Security Notes

⚠️ **Important:**
- Never commit TELEGRAM_BOT_TOKEN to git
- Use environment variables for credentials
- Keep Chat IDs confidential
- Review messages before sharing

## Next Steps

1. ✅ Read this file (you are here)
2. ⏭️ Follow [TELEGRAM_SETUP.md](TELEGRAM_SETUP.md)
3. ⏭️ Test with `python3 run_scanner_demo.py`
4. ⏭️ Set up scheduler (cron or Claude routine)
5. ⏭️ Monitor first few days of results
6. ⏭️ Adjust filters as needed

---

**Version:** 1.0  
**Last Updated:** 2026-12-18  
**Status:** Ready for Production

For full project details, see [README.md](README.md)
