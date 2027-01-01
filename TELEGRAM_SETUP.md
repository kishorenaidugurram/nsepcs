# NSE F&O Scanner - Telegram Integration Setup

## Overview
This guide explains how to set up Telegram notifications for the NSE F&O PCS Scanner. Once configured, the scanner will automatically send qualifying stocks to your Telegram chat.

---

## Step 1: Create a Telegram Bot

### 1.1 Start BotFather
Open Telegram and search for `@BotFather` (official Telegram bot for creating bots)

### 1.2 Create a new bot
- Send `/newbot` to BotFather
- Give your bot a name (e.g., "NSE PCS Scanner")
- Give it a username (e.g., "nse_pcs_scanner_bot")
- BotFather will provide you with a **BOT TOKEN**
  - Example: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`
  - **Keep this token safe - don't share it!**

### 1.3 Get your Chat ID
You need to find your Telegram user ID to receive messages:

#### Option A: Using the Bot Itself
1. Start your newly created bot by searching for its username
2. Send any message to the bot
3. Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
   - Replace `<YOUR_BOT_TOKEN>` with your actual token
4. In the response, find the `chat.id` field - this is your **CHAT ID**

#### Option B: Using BotFather
1. Send `/mybots` to @BotFather
2. Select your bot
3. Send `/token` to get your bot token (with chat ID info)

#### Option C: Using Online Tools
- Search for "Telegram Chat ID Bot" online
- Start the bot and send it a message
- It will return your Chat ID

---

## Step 2: Set Environment Variables

The scanner reads these environment variables:
- `TELEGRAM_BOT_TOKEN` - Your bot token from BotFather
- `TELEGRAM_CHAT_ID` - Your Telegram Chat ID

### For Local Testing
Create a `.env` file in the project root:
```bash
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_CHAT_ID=987654321
```

Then load it before running:
```bash
export $(cat .env | xargs)
python3 telegram_scanner.py
```

### For Scheduled Tasks (Cloud/Server)
Set environment variables in your deployment:

#### If using a scheduled task platform:
1. Go to Environment Variables section
2. Add:
   - `TELEGRAM_BOT_TOKEN` = your token
   - `TELEGRAM_CHAT_ID` = your chat id

#### If using Docker:
```dockerfile
ENV TELEGRAM_BOT_TOKEN=your_token_here
ENV TELEGRAM_CHAT_ID=your_chat_id_here
```

#### If using systemd/cron:
```bash
# In your cron job or systemd service
export TELEGRAM_BOT_TOKEN="123456789:ABCdefGHIjklMNOpqrsTUVwxyz"
export TELEGRAM_CHAT_ID="987654321"
python3 /path/to/telegram_scanner.py
```

---

## Step 3: Run the Scanner

### Direct Execution
```bash
# Set environment variables
export TELEGRAM_BOT_TOKEN="your_token"
export TELEGRAM_CHAT_ID="your_chat_id"

# Run the scanner
python3 telegram_scanner.py
```

### Output Example
```
🎯 NSE F&O PCS Scanner
📅 2027-01-01 15:30:45 IST

🔍 Scanning 30 stocks...

[ 1/30] RELIANCE     ✅ Strength: 78%
[ 2/30] TCS          ❌ No signal
[ 3/30] HDFCBANK     ✅ Strength: 72%
...

======================================================================
✅ Found 5 qualifying stocks

✅ Telegram message sent!
```

---

## Step 4: Automated Scheduling

### Option A: Cron Job (Linux/Mac)
```bash
# Run every day at 9:30 AM
30 9 * * * cd /home/user/nsepcs && export TELEGRAM_BOT_TOKEN="..." && export TELEGRAM_CHAT_ID="..." && python3 telegram_scanner.py

# Run every 4 hours
0 */4 * * * cd /home/user/nsepcs && source ~/.env && python3 telegram_scanner.py
```

### Option B: GitHub Actions
Create `.github/workflows/scanner.yml`:
```yaml
name: NSE F&O Scanner

on:
  schedule:
    - cron: '30 9 * * 1-5'  # 9:30 AM on weekdays

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run scanner
        env:
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
        run: python3 telegram_scanner.py
```

### Option C: Cloud Platforms
- **AWS Lambda**: Set environment variables in function configuration
- **Google Cloud Functions**: Set environment variables in function deployment
- **Heroku**: Use `heroku config:set` command
- **Vercel/Netlify**: Set in Environment Variables section

---

## Security Best Practices

### ⚠️ Never commit secrets to Git
1. Add to `.gitignore`:
   ```bash
   .env
   .env.local
   secrets/
   ```

2. Use environment variables or secret management services

3. If accidentally committed, regenerate your bot token immediately:
   - Go to @BotFather → /mybots → your bot → /revoke
   - Then use `/newtoken` to generate a new token

### 🔒 Token Safety
- Keep your bot token secret - it can be used to impersonate your bot
- Use different bots for different environments (dev, staging, prod)
- Rotate tokens regularly (optional)

---

## Troubleshooting

### ❌ "Telegram credentials not configured"
**Solution**: Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` environment variables

### ❌ "Failed to send Telegram message"
Check:
- Is your bot token correct?
- Is your chat ID correct?
- Have you sent at least one message to the bot first?
- Check your network connection

### ❌ "Invalid chat_id"
**Solution**: 
- Make sure the chat ID is a number (not a username)
- Start the bot and send it a message before trying to send programmatically

### ❌ "Unauthorized"
**Solution**:
- Regenerate your bot token in @BotFather
- Make sure you're using the latest token

### ✅ Testing
To test your setup:
```python
import os
import requests

token = os.getenv('TELEGRAM_BOT_TOKEN')
chat_id = os.getenv('TELEGRAM_CHAT_ID')

url = f"https://api.telegram.org/bot{token}/sendMessage"
data = {
    'chat_id': chat_id,
    'text': 'Test message from NSE Scanner',
    'parse_mode': 'Markdown'
}

response = requests.post(url, data=data)
print(response.status_code, response.text)
```

---

## Advanced Configuration

### Custom Telegram Groups
To send to a group instead of personal chat:
1. Create a Telegram group
2. Add your bot to the group
3. Send a message to the group
4. Get the group chat ID (usually negative number like `-123456789`)
5. Use that as `TELEGRAM_CHAT_ID`

### Multiple Recipients
Create a channel and add your bot:
1. Create a Telegram channel (public or private)
2. Add your bot as administrator
3. Get the channel username or ID
4. Use as `TELEGRAM_CHAT_ID`

### Rich Formatting
The scanner supports Markdown formatting:
- `*bold*` for bold text
- `_italic_` for italic
- `[link text](https://example.com)` for links
- Use to make messages more readable

---

## Daily Scheduling Example

### Using Claude's Scheduled Tasks
If using Claude Code scheduled tasks:

1. Go to your task configuration
2. Set these environment variables:
   ```
   TELEGRAM_BOT_TOKEN=your_token
   TELEGRAM_CHAT_ID=your_chat_id
   ```

3. Set the run command:
   ```bash
   python3 /home/user/nsepcs/telegram_scanner.py
   ```

4. Set the schedule:
   - Every day at 9:30 AM (after market opens)
   - Or hourly for frequent updates
   - Or every 4 hours for multiple daily scans

---

## Scanner Output Format

### Telegram Message Example
```
🎯 NSE F&O Scanner - 2027-01-01 15:30 IST
📊 Found 5 stocks:

1. RELIANCE - ₹2,850.50
   📈 RSI: 58 | Volume: 2.3x
   💪 Strength: 82% | RSI bullish, Above SMA20, High volume

2. HDFCBANK - ₹1,620.75
   📈 RSI: 52 | Volume: 1.8x
   💪 Strength: 71% | RSI gaining strength, Above SMA20

...
```

---

## Support

For issues with:
- **Telegram Bot Setup**: Contact [@BotFather](https://t.me/botfather)
- **Scanner Logic**: Check TELEGRAM_SETUP.md or README.md
- **Deployment**: Check your cloud platform documentation

---

## Additional Resources

- [Telegram Bot API](https://core.telegram.org/bots/api)
- [BotFather Commands](https://core.telegram.org/bots#botfather)
- [Telegram Bot Security](https://core.telegram.org/bots/security)

---

**Last Updated**: 2027-01-01  
**Status**: ✅ Ready to use
