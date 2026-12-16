# NSE F&O PCS Scanner - Scheduled Task Setup

## 📋 Overview

The stock scanner has been configured to run automatically and send filtered results to your Telegram account. This runs your stock screening analysis and reports which stocks meet your filter criteria.

## 🚀 Quick Start

### 1. Setup Telegram Integration (One-time)

```bash
# Make the setup script executable
chmod +x setup_telegram.sh

# Run the setup
./setup_telegram.sh
```

This will guide you through:
- Getting a Telegram Bot Token from @BotFather
- Getting your Chat ID from @userinfobot
- Testing the connection

**Or manually set environment variables:**
```bash
export TELEGRAM_BOT_TOKEN="your_token_here"
export TELEGRAM_CHAT_ID="your_chat_id_here"
```

### 2. Test the Scanner

**Demo mode (works immediately):**
```bash
python run_scan_demo.py
```

**Real data mode (requires network access):**
```bash
python run_scan_and_telegram.py
```

### 3. Schedule Regular Runs

The scanner can be scheduled to run automatically. See setup instructions below.

## 📂 Files Created

| File | Purpose |
|------|---------|
| `run_scan_and_telegram.py` | Main scanner with real data fetching |
| `run_scan_demo.py` | Demo scanner with synthetic data for testing |
| `setup_telegram.sh` | Setup script for Telegram credentials |
| `TELEGRAM_SETUP.md` | Detailed Telegram configuration guide |
| `SCHEDULED_TASK_README.md` | This file |

## 🔧 Configuration

### Filter Criteria

Edit the filter settings in the scanner files:

```python
FILTER_CRITERIA = {
    'min_pattern_strength': 65,      # Pattern quality (0-100)
    'min_confidence': 'MEDIUM',      # LOW, MEDIUM, HIGH
    'min_rsi': 40,                   # Minimum RSI
    'max_rsi': 75,                   # Maximum RSI
    'min_adx': 20,                   # Trend strength
    'min_volume_ratio': 1.5,         # Volume spike
}
```

### Stock Selection

Modify stock lists in the scanner:

```python
TIER_1_STOCKS = [...]  # Add/remove stocks
TIER_2_STOCKS = [...]
```

## 📊 What You'll Get

Each Telegram message includes:

- **Scan Time**: When the analysis was run
- **Filtered Results**: Stocks meeting your criteria
- **For Each Stock**:
  - Current Price
  - Pattern Type
  - Strength Score (0-100%)
  - RSI Indicator
  - ADX Trend Strength
  - Volume Information
- **Confidence Level**: 🟢 HIGH, 🟡 MEDIUM, 🔴 LOW

Example:
```
📈 NSE F&O PCS SCANNER REPORT
Time: 2026-12-16 09:30:00

✅ RESULTS: 6 Stocks Found

RELIANCE 🟢
Price: ₹2850.50
Pattern: Bullish Momentum
Strength: 78% | RSI: 62.5 | ADX: 28.3
Volume: 1.80x avg
```

## 🕐 Scheduling

### Linux/Mac - Cron

1. Open crontab:
   ```bash
   crontab -e
   ```

2. Add a line to run daily at 9:30 AM (after market opens):
   ```bash
   30 9 * * 1-5 cd /home/user/nsepcs && TELEGRAM_BOT_TOKEN=your_token TELEGRAM_CHAT_ID=your_id python run_scan_and_telegram.py
   ```

3. Or run multiple times daily:
   ```bash
   # 9:30 AM, 1:00 PM, 3:00 PM (Mon-Fri)
   30 9 * * 1-5 cd /home/user/nsepcs && source ~/.env && python run_scan_and_telegram.py
   0 13 * * 1-5 cd /home/user/nsepcs && source ~/.env && python run_scan_and_telegram.py
   0 15 * * 1-5 cd /home/user/nsepcs && source ~/.env && python run_scan_and_telegram.py
   ```

### Store Credentials Securely

Create a `.env` file (don't commit to git):

```bash
# .env
export TELEGRAM_BOT_TOKEN="123456789:ABCDefGhIjklmnoPQRStuvwxyzABCDEf"
export TELEGRAM_CHAT_ID="123456789"
```

Then in crontab:
```bash
30 9 * * 1-5 cd /home/user/nsepcs && source .env && python run_scan_and_telegram.py
```

### Windows - Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Name: "NSE PCS Scanner"
4. Set trigger: Daily at 9:30 AM
5. Set action:
   - Program: `python`
   - Arguments: `run_scan_and_telegram.py`
   - Start in: `C:\path\to\nsepcs`

## 🚨 Troubleshooting

### Telegram messages not being sent?

1. **Check credentials are set:**
   ```bash
   echo $TELEGRAM_BOT_TOKEN
   echo $TELEGRAM_CHAT_ID
   ```

2. **Test manually:**
   ```bash
   python run_scan_demo.py
   ```

3. **Check network access:**
   - Verify you have internet connectivity
   - Telegram API may require specific network configuration

### No stocks found in results?

1. Adjust filter criteria to be less strict
2. Check market hours (NSE: 9:15 AM - 3:30 PM IST)
3. Verify data source is working (run demo first)

### Schedule not running?

1. Check crontab is correctly configured:
   ```bash
   crontab -l
   ```

2. Check logs:
   ```bash
   # Redirect cron output
   30 9 * * 1-5 cd /home/user/nsepcs && source .env && python run_scan_and_telegram.py >> scan.log 2>&1
   ```

## 📈 How It Works

1. **Data Fetching**: Gets 3 months of historical stock data
2. **Analysis**: Calculates technical indicators:
   - RSI (Relative Strength Index)
   - ADX (Average Directional Index)
   - Volume ratios
   - Moving averages
3. **Filtering**: Applies your criteria
4. **Sorting**: Ranks by pattern strength
5. **Reporting**: Sends top results to Telegram

## 💡 Tips

- **Market Hours**: Run during trading hours (9:15 AM - 3:30 PM IST) for real data
- **Multiple Scans**: Schedule several times daily to catch intraday moves
- **Customize Filters**: Adjust to find stocks that match your trading style
- **Demo First**: Test with `run_scan_demo.py` before scheduling real scans
- **Monitor Results**: Track which stocks actually trade well for you

## ⚠️ Disclaimer

**Educational Purpose Only**
- This tool is for learning and analysis
- Not financial advice - consult qualified advisors
- Options trading carries substantial risk
- Never risk more than you can afford to lose
- Always do your own research
- Paper trade before live trading

## 🔗 Resources

- **Telegram Setup**: See `TELEGRAM_SETUP.md`
- **Technical Analysis**: Learn about RSI, ADX, volume analysis
- **NSE Market Data**: https://www.nseindia.com
- **Options Trading**: Learn basics before using live

## ✅ Verification Checklist

- [ ] Telegram Bot Token obtained from @BotFather
- [ ] Chat ID obtained and verified
- [ ] Environment variables set
- [ ] Demo scanner tested successfully
- [ ] Telegram message received in test
- [ ] Real scanner tested (if network available)
- [ ] Cron job configured and running
- [ ] Backups created of configuration
- [ ] Market hours verified (IST timezone)
- [ ] Disclaimer understood

## 📞 Getting Help

If you encounter issues:
1. Check this README
2. See `TELEGRAM_SETUP.md` for detailed setup
3. Run demo mode to test separately
4. Check logs for error messages
5. Verify network connectivity
6. Review filter criteria

---

**Last Updated**: 2026-12-16
**Status**: Ready to use
**Network**: Restricted (use demo mode in this environment)
