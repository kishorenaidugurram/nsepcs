# NSE F&O Telegram Scanner - Quick Start

## 🚀 5-Minute Setup

### 1. Get Your Telegram Credentials
```bash
# Contact @BotFather on Telegram
# Send /newbot
# Get: BOT_TOKEN (like 123456789:ABCdefGHI...)

# Then visit this URL in your browser:
# https://api.telegram.org/bot{YOUR_BOT_TOKEN}/getUpdates
# Find "chat.id" - this is your CHAT_ID
```

### 2. Set Environment Variables
```bash
export TELEGRAM_BOT_TOKEN="your_token_here"
export TELEGRAM_CHAT_ID="your_chat_id_here"
```

### 3. Run the Scanner
```bash
cd /home/user/nsepcs
python3 telegram_scanner.py
```

### 4. Check Telegram
You'll receive a message like:
```
🎯 NSE F&O Scanner - 2027-01-01 15:30 IST
📊 Found 5 stocks:

1. RELIANCE - ₹2,850.50
   📈 RSI: 58 | Volume: 2.3x
   💪 Strength: 82% | Bullish signals
```

---

## 📋 Filter Criteria

Stocks that meet ALL criteria are sent:
- ✅ Volume > 1.5x average
- ✅ RSI between 40-70 (optimal zone)
- ✅ Price above SMA50 (uptrend)
- ✅ Technical signals detected

---

## ⏰ Automate (Cron Job)

```bash
# Edit crontab
crontab -e

# Add this line (runs at 9:30 AM)
30 9 * * * cd /home/user/nsepcs && \
  export TELEGRAM_BOT_TOKEN="..." && \
  export TELEGRAM_CHAT_ID="..." && \
  python3 telegram_scanner.py

# For every 4 hours:
0 */4 * * * cd /home/user/nsepcs && source ~/.env && python3 telegram_scanner.py
```

---

## 🔧 Configuration

Edit `telegram_scanner.py` to customize:

```python
STOCKS_TO_SCAN = [
    'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS',
    # Add more stocks...
]
```

---

## 🆘 Troubleshoot

| Problem | Solution |
|---------|----------|
| ❌ No message | Check TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID |
| ❌ Invalid token | Regenerate in @BotFather |
| ❌ Invalid chat_id | Start your bot, send a message, check getUpdates |
| ✅ Success | Check your Telegram! |

---

## 📚 Full Documentation

See `TELEGRAM_SETUP.md` for:
- Complete setup guide
- Multiple scheduling options
- Security best practices
- Advanced configurations
- Troubleshooting guide

---

## 📞 Support

Questions? Check:
1. `TELEGRAM_SETUP.md` - Full setup guide
2. `README.md` - Scanner documentation
3. Terminal output - Error messages

---

**Ready to go!** 🚀
